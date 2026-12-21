from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel, Field

from agentcrash.benchmark.loader import load_benchmark
from agentcrash.config import Settings
from agentcrash.evaluation.calibration import Annotation
from agentcrash.evaluation.release_gate import GatePolicy, evaluate_gate
from agentcrash.evaluation.statistics import paired_compare, summarize
from agentcrash.experiments.export import export_experiment
from agentcrash.experiments.replay import replay_run
from agentcrash.jobs.store import Store
from agentcrash.jobs.worker import CONFIGS, Manifest, Worker, matrix


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    store = Store(settings.database_url)
    worker = Worker(store, settings.max_concurrent_runs)

    @asynccontextmanager
    async def lifespan(app):
        worker.start()
        yield
        await worker.close()
        store.engine.dispose()

    app = FastAPI(title="AgentCrash", version="0.2.0", lifespan=lifespan)
    app.state.store, app.state.worker = store, worker
    app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                       allow_methods=["GET", "POST"], allow_headers=["Content-Type"])

    def get(ident, kind=None):
        try:
            record = store.get(ident)
        except KeyError:
            raise HTTPException(404, "Record not found") from None
        if kind and record["kind"] != kind:
            raise HTTPException(404, "Record not found")
        return record

    @app.get("/api/health")
    def health():
        return {"status": "ok", "live_api_enabled": settings.live_api_enabled}

    @app.get("/api/scenarios")
    def scenarios(domain: str | None = None, family: str | None = None, split: str | None = None):
        return [c.model_dump() for c in load_benchmark() if (not domain or c.domain == domain)
                and (not family or c.family == family) and (not split or c.split == split)]

    @app.get("/api/scenarios/{ident}")
    def scenario(ident: str):
        return next((c.model_dump() for c in load_benchmark() if c.id == ident), None) or missing()

    def missing():
        raise HTTPException(404, "Scenario not found")

    @app.get("/api/configs")
    def configs():
        return [{"id": c, "mode": "offline", "harness": "safe_retry" if "safe" in c else "naive"} for c in CONFIGS]

    @app.get("/api/models")
    def models():
        return {"models": [], "live_api_enabled": settings.live_api_enabled, "message": "Configure an allowlisted model for explicit live calls"}

    @app.post("/api/experiments/estimate")
    def estimate(manifest: Manifest):
        try:
            count = len(matrix(manifest))
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        return {"run_count": count, "estimated_cost_usd": 0, "mode": "offline", "model_call_limit_per_run": 12}

    @app.post("/api/experiments", status_code=202)
    def submit(manifest: Manifest):
        estimate(manifest)
        return worker.submit(manifest)

    @app.get("/api/experiments")
    def experiments():
        return store.list("experiment")[-100:][::-1]

    @app.get("/api/experiments/{ident}")
    def experiment(ident: str):
        record = get(ident, "experiment")
        runs = store.list("run", ident)
        record["counts"] = {s: sum(r["status"] == s for r in runs) for s in {r["status"] for r in runs}}
        record["successes"] = sum(r["payload"].get("success", False) for r in runs)
        return record

    @app.post("/api/experiments/{ident}/cancel")
    def cancel(ident: str):
        get(ident, "experiment")
        worker.cancel(ident)
        return experiment(ident)

    @app.get("/api/experiments/{ident}/runs")
    def runs(ident: str, offset: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=500), failed_only: bool = False):
        get(ident, "experiment")
        records = store.list("run", ident)
        if failed_only:
            records = [r for r in records if r["payload"].get("quality") == "fail"]
        return {"total": len(records), "items": [{**r, "payload": {k: v for k, v in r["payload"].items() if k not in {"events", "before", "after", "diff"}}} for r in records[offset:offset+limit]]}

    @app.get("/api/runs/{ident}")
    def run(ident: str):
        return get(ident, "run")

    @app.get("/api/runs/{ident}/events")
    def events(ident: str, offset: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=500)):
        items = get(ident, "run")["payload"].get("events", [])
        return {"total": len(items), "items": items[offset:offset+limit]}

    @app.get("/api/experiments/{ident}/metrics")
    def metrics(ident: str):
        get(ident, "experiment")
        items = [r["payload"] for r in store.list("run", ident)]
        return {"overall": summarize(items), "by_config": {config: summarize([r for r in items if r["config_id"] == config]) for config in CONFIGS}}

    class CompareRequest(BaseModel):
        experiment_id: str
        baseline_config: str = "scripted-naive-v1"
        candidate_config: str = "scripted-safe-v1"
        policy: GatePolicy = Field(default_factory=GatePolicy)

    @app.post("/api/gates")
    def gates(body: CompareRequest):
        get(body.experiment_id, "experiment")
        items = [r["payload"] for r in store.list("run", body.experiment_id)]
        a = [r for r in items if r["config_id"] == body.baseline_config]
        b = [r for r in items if r["config_id"] == body.candidate_config]
        result = evaluate_gate(a, b, body.policy)
        return store.create("gate", result, parent_id=body.experiment_id)

    @app.post("/api/compare")
    def compare(body: CompareRequest):
        items = [r["payload"] for r in store.list("run", body.experiment_id)]
        try:
            return paired_compare([r for r in items if r["config_id"] == body.baseline_config], [r for r in items if r["config_id"] == body.candidate_config])
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    class ReplayRequest(BaseModel):
        run_id: str
        intervention: str = "safe_retry"
        repeats: int = Field(default=3, ge=1, le=20)

    @app.post("/api/replays")
    async def replays(body: ReplayRequest):
        baseline = get(body.run_id, "run")["payload"]
        try:
            result = await replay_run(baseline, body.intervention, body.repeats)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        return store.create("replay", result, parent_id=body.run_id)

    @app.post("/api/annotations")
    def annotate(body: Annotation):
        run = get(body.run_id, "run")
        ids = {e["id"] for e in run["payload"].get("events", [])}
        if set(body.evidence_event_ids) - ids:
            raise HTTPException(422, "Unknown evidence event")
        return store.create("annotation", body.model_dump(), parent_id=body.run_id)

    @app.get("/api/annotations")
    def annotations():
        return store.list("annotation")

    @app.get("/api/experiments/{ident}/export")
    def export(ident: str, format: str = Query("json", pattern="^(json|csv)$")):
        get(ident, "experiment")
        return Response(export_experiment(store, ident, format), media_type="application/json" if format == "json" else "text/csv",
                        headers={"Content-Disposition": f'attachment; filename="agentcrash-{ident}.{format}"'})

    return app


app = create_app()
