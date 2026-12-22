import asyncio
import copy
from contextlib import suppress

import httpx

from ai_eval.budget import Budget, BudgetExceeded
from ai_eval.provider import ProviderError, call_bound, generation_body, judgment_body
from ai_eval.rubric import aggregate_score, validate_judgment

EXPECTED_ERRORS = (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError)


class RunService:
    def __init__(self, store, provider, settings):
        self.store, self.provider, self.settings = store, provider, settings
        self.tasks = set()
        self.cancelled = set()
        self.slots = asyncio.Semaphore(2)

    def start(self, plan):
        answers = [
            {
                "id": f"answer-{i + 1}",
                "question": slot["question"],
                "source_model": slot["source_model"],
                "answer": plan["request"]["response"].strip()
                if plan["request"]["mode"] == "paste"
                else "",
                "status": "queued",
                "generation": None,
                "review": None,
                "grade": None,
                "error": None,
            }
            for i, slot in enumerate(plan["slots"])
        ]
        run = self.store.save_run(
            {
                "status": "queued",
                "request": plan["request"],
                "rubric": plan["rubric"],
                "judge_model": plan["request"]["judge_model"],
                "pricing_snapshot": {
                    name: model["pricing"] for name, model in plan["models"].items()
                },
                "limits": {
                    "answer_tokens": self.settings.max_answer_tokens,
                    "review_tokens": self.settings.max_output_tokens,
                },
                "planned_model_calls": plan["model_calls"],
                "answers": answers,
                "cost": {
                    "reserved_usd": plan["reserved_usd"],
                    "budget_usd": plan["request"]["budget_usd"],
                    "recorded_usd": 0,
                    "complete": True,
                },
                "notice": "AI judgments can be wrong. Scores from a small practice set are not official benchmark results.",
            }
        )
        task = asyncio.create_task(self.execute(copy.deepcopy(run), plan))
        self.tasks.add(task)
        task.add_done_callback(self.tasks.discard)
        return run

    def is_cancelled(self, ident, plan):
        return (
            ident in self.cancelled
            or not self.provider.connected
            or plan["session_id"] != self.provider.session_id
        )

    async def call(self, body, model, budget, run, plan):
        if self.is_cancelled(run["id"], plan):
            raise asyncio.CancelledError
        amount = await budget.reserve(call_bound(body, model))
        observed = None
        try:
            if self.is_cancelled(run["id"], plan):
                observed = 0
                raise asyncio.CancelledError
            payload = await self.provider.complete(body)
            observed = payload["recorded_cost_usd"]
            if observed is not None:
                run["cost"]["recorded_usd"] += observed
            return payload
        finally:
            await budget.settle(amount, observed)
            if observed is None:
                run["cost"]["complete"] = False
            run["cost"]["accounted_usd"] = float(budget.used)
            self.store.update_run(run)

    async def execute(self, run, plan):
        budget = Budget(plan["request"]["budget_usd"])
        try:
            async with self.slots:
                run["status"] = "running"
                self.store.update_run(run)
                for row in run["answers"]:
                    if self.is_cancelled(run["id"], plan):
                        raise asyncio.CancelledError
                    try:
                        if plan["request"]["mode"] == "generate":
                            row["status"] = "generating"
                            self.store.update_run(run)
                            body = generation_body(
                                row["question"]["prompt"],
                                row["source_model"],
                                self.settings.max_answer_tokens,
                            )
                            generated = await self.call(
                                body,
                                plan["models"][row["source_model"]],
                                budget,
                                run,
                                plan,
                            )
                            row["answer"] = generated["content"]
                            row["generation"] = {
                                k: v for k, v in generated.items() if k != "content"
                            }
                        row["status"] = "evaluating"
                        self.store.update_run(run)
                        body = judgment_body(
                            row["question"]["prompt"],
                            row["answer"],
                            row["question"]["reference"],
                            run["judge_model"],
                            self.settings.max_output_tokens,
                        )
                        reviewed = await self.call(
                            body, plan["models"][run["judge_model"]], budget, run, plan
                        )
                        row["review"] = {
                            k: v for k, v in reviewed.items() if k != "content"
                        }
                        if reviewed["truncated"]:
                            raise ProviderError("Reviewer output hit the token limit")
                        grade = validate_judgment(reviewed["content"], row["answer"])
                        row["grade"] = {
                            **grade,
                            "aggregate": aggregate_score(grade),
                            "correctness_basis": "Reference-assisted AI judgment"
                            if row["question"]["reference"]
                            else "Model knowledge only; not independently fact-checked",
                        }
                        row["status"] = "completed"
                    except EXPECTED_ERRORS as exc:
                        row["status"] = "error"
                        row["error"] = describe_error(exc)
                        row["error_class"] = type(exc).__name__
                    self.store.update_run(run)
                successes = sum(r["status"] == "completed" for r in run["answers"])
                run["status"] = (
                    "completed"
                    if successes == len(run["answers"])
                    else "partial"
                    if successes
                    else "error"
                )
        except asyncio.CancelledError:
            run["status"] = "cancelled"
            for row in run["answers"]:
                if row["status"] in {"queued", "generating", "evaluating"}:
                    row["status"] = "cancelled"
            run["notice"] = (
                "New model calls were stopped. Any in-flight request may still be billed. Completed answers and grades were preserved."
            )
        except Exception as exc:  # noqa: BLE001 - keep partial evidence at the background task boundary
            run["status"] = "error"
            run["notice"] = (
                f"The evaluation stopped ({type(exc).__name__}). Completed results were preserved."
            )
        finally:
            self.store.update_run(run)
            self.cancelled.discard(run["id"])

    def cancel(self, ident):
        self.cancelled.add(ident)

    async def close(self):
        for task in list(self.tasks):
            task.cancel()
        for task in list(self.tasks):
            with suppress(asyncio.CancelledError):
                await task


def describe_error(exc):
    if isinstance(exc, BudgetExceeded):
        return "Budget cannot cover another call. Raise the budget or choose a lower-priced model for a new evaluation."
    if isinstance(exc, httpx.HTTPStatusError):
        status = exc.response.status_code
        if status in {401, 403}:
            return "The provider rejected the API key or model permission. Reconnect a valid key or choose another model. No score was assigned."
        if status == 402:
            return "The provider reported insufficient credits. Check your OpenRouter balance before trying again. No score was assigned."
        if status == 429:
            return "The model is rate-limited. Try another model or wait before approving a new run. No score was assigned."
        if status >= 500:
            return "The selected model or provider is unavailable. Try another model. No score was assigned."
    if isinstance(exc, httpx.TimeoutException):
        return "The provider timed out. No retry was made and billing may be unknown. No score was assigned."
    return "The model response could not be validated against the rubric. Any returned answer was kept, without a fabricated score."
