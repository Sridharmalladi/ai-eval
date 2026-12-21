import asyncio
import random
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from agentcrash.benchmark.loader import digest, load_benchmark
from agentcrash.experiments.runner import run_case

CONFIGS = ["scripted-naive-v1", "scripted-safe-v1"]


class Manifest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(default="Offline retail comparison", max_length=200)
    scenario_ids: list[str] = Field(default_factory=list, max_length=100)
    scenario_filter: dict = Field(default_factory=lambda: {"split": "public"})
    config_ids: list[str] = Field(
        default_factory=lambda: CONFIGS.copy(), min_length=1, max_length=10
    )
    faults: list[Literal["none", "before_commit", "after_commit", "transient_503"]] = [
        "none",
        "after_commit",
    ]
    repeats: int = Field(default=3, ge=1, le=20)
    seed: int = 42
    mode: Literal["offline"] = "offline"
    budget_usd: float = Field(default=0, ge=0, le=0)


def matrix(manifest):
    if any(c not in CONFIGS for c in manifest.config_ids):
        raise ValueError("Unknown agent configuration")
    cases = load_benchmark()
    if manifest.scenario_ids:
        if set(manifest.scenario_ids) - {c.id for c in cases}:
            raise ValueError("Unknown scenario")
        cases = [c for c in cases if c.id in manifest.scenario_ids]
    else:
        cases = [
            c
            for c in cases
            if all(
                getattr(c, k, None) == v for k, v in manifest.scenario_filter.items()
            )
        ]
    slots = [
        (c, config, fault, r)
        for c in cases
        for config in manifest.config_ids
        for fault in manifest.faults
        if fault in c.allowed_faults
        for r in range(manifest.repeats)
    ]
    if not slots or len(slots) > 5000:
        raise ValueError("Matrix must contain 1–5000 compatible runs")
    random.Random(manifest.seed).shuffle(slots)
    return slots


class Worker:
    def __init__(self, store, concurrency=2, settings=None):
        self.store = store
        self.settings = settings
        self.budgets = {}
        self.concurrency = concurrency
        self.task = None
        self.wakeup = asyncio.Event()
        self.stopping = False

    def submit(self, manifest):
        slots = matrix(manifest)
        payload = {
            "manifest": manifest.model_dump(),
            "manifest_hash": digest(manifest.model_dump()),
            "total": len(slots),
        }
        exp = self.store.create("experiment", payload, "queued")
        for case, config, fault, repeat in slots:
            self.store.create(
                "run",
                {
                    "scenario": case.model_dump(),
                    "config_id": config,
                    "fault": fault,
                    "repeat_index": repeat,
                },
                "queued",
                exp["id"],
            )
        self.wakeup.set()
        return exp

    def start(self):
        self.store.interrupt_running()
        self.task = asyncio.create_task(self.loop())

    async def close(self):
        self.stopping = True
        self.wakeup.set()
        if self.task:
            await self.task

    def cancel(self, ident):
        if self.store.get(ident)["status"] not in {"queued", "running"}:
            return
        self.store.update(ident, status="cancelled")
        for run in self.store.list("run", ident):
            if run["status"] == "queued":
                self.store.update(run["id"], status="cancelled")

    async def process(self, record):
        try:
            await self.process_run(record)
        except Exception as exc:  # noqa: BLE001 - job boundary must preserve failed jobs
            self.store.update(
                record["id"],
                {
                    **self.store.get(record["id"])["payload"],
                    "quality": "not_evaluable",
                    "stop_reason": type(exc).__name__,
                },
                "infra_error",
            )

    async def process_run(self, record):
        from agentcrash.benchmark.loader import Scenario

        parent = record["parent_id"]
        if self.store.get(parent)["status"] == "cancelled":
            return
        p = record["payload"]
        self.store.update(record["id"], status="running")
        adapter = None
        if p.get("live"):
            from agentcrash.agents.openrouter import OpenRouterAgent
            from agentcrash.experiments.budget import Budget

            details = p["live"]
            if not self.settings or not self.settings.live_api_enabled:
                self.store.update(
                    record["id"],
                    {**p, "quality": "not_evaluable", "stop_reason": "live_disabled"},
                    "infra_error",
                )
                return
            budget = self.budgets.setdefault(parent, Budget(details["budget_usd"]))
            adapter = OpenRouterAgent(
                details["model_id"],
                self.settings.openrouter_api_key.get_secret_value(),
                budget,
                details["pricing"],
                base_url=self.settings.openrouter_base_url,
                enabled=True,
                allowlist=self.settings.live_model_allowlist.split(","),
                provider=details.get("provider"),
                max_output=self.settings.max_output_tokens,
            )

        def checkpoint(box):
            self.store.update(
                record["id"],
                {
                    **p,
                    **box.snapshot(),
                    "events": box.events,
                    "quality": "not_evaluable",
                    "mode": "live" if adapter else "offline_scripted",
                },
            )

        result = await run_case(
            Scenario.model_validate(p["scenario"]),
            p["config_id"],
            p["fault"],
            p["repeat_index"],
            adapter=adapter,
            on_progress=checkpoint,
            cancelled=lambda: (
                self.stopping or self.store.get(parent)["status"] == "cancelled"
            ),
        )
        if adapter:
            result["cost"] = (
                float(adapter.recorded_cost) if adapter.complete_cost else None
            )
            result["cost_status"] = "recorded" if adapter.complete_cost else "unknown"
            result["pricing_snapshot"] = p["live"]["pricing"]
        self.store.update(record["id"], result, result["status"])

    async def loop(self):
        while not self.stopping:
            active = [
                e
                for e in self.store.list("experiment")
                if e["status"] in {"queued", "running"}
            ]
            if not active:
                self.wakeup.clear()
                await self.wakeup.wait()
                continue
            for exp in active:
                self.store.update(exp["id"], status="running")
                queued = [
                    r
                    for r in self.store.list("run", exp["id"])
                    if r["status"] == "queued"
                ]
                for i in range(0, len(queued), self.concurrency):
                    if (
                        self.stopping
                        or self.store.get(exp["id"])["status"] == "cancelled"
                    ):
                        break
                    await asyncio.gather(
                        *(self.process(r) for r in queued[i : i + self.concurrency])
                    )
                    await asyncio.sleep(0)
                if self.store.get(exp["id"])["status"] != "cancelled":
                    self.store.update(
                        exp["id"],
                        status="interrupted" if self.stopping else "completed",
                    )
