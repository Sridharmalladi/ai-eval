import json
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta

import httpx
from fastapi import FastAPI, HTTPException, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from ai_eval import reviewer
from ai_eval.auto_api import router as automatic_router
from ai_eval.config import Settings
from ai_eval.evaluator import evaluate
from ai_eval.provider import Provider
from ai_eval.run_service import RunService
from ai_eval.schemas import EvaluationInput
from ai_eval.storage import Store


def create_app(settings=None):
    settings = settings or Settings()
    store = Store(settings.database_url)
    provider = Provider(settings)
    service = RunService(store, provider, settings)

    @asynccontextmanager
    async def lifespan(app):
        store.interrupt_runs()
        yield
        await service.close()
        store.engine.dispose()

    app = FastAPI(title="AI Eval", version="1.0.0", lifespan=lifespan)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        return JSONResponse(
            status_code=422,
            content={
                "detail": [
                    {"loc": list(e["loc"]), "msg": e["msg"], "type": e["type"]}
                    for e in exc.errors()
                ]
            },
        )

    app.state.store = store
    app.state.service = service
    app.include_router(automatic_router(store, provider, service, settings))
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Content-Type"],
    )

    def get(ident):
        try:
            return store.get(ident)
        except KeyError:
            raise HTTPException(404, "Evaluation not found") from None

    @app.get("/api/health")
    def health():
        return {
            "status": "ok",
            "app": "AI Eval",
            "ai_review_enabled": settings.live_api_enabled
            and bool(settings.openrouter_api_key.get_secret_value()),
        }

    @app.post(
        "/api/evaluations",
        status_code=201,
        tags=["Legacy text checks"],
        deprecated=True,
    )
    def create(data: EvaluationInput):
        return store.save(evaluate(data))

    @app.get("/api/evaluations", tags=["Legacy text checks"], deprecated=True)
    def history():
        return [
            {
                "id": r["id"],
                "created_at": r["created_at"],
                "prompt": r["input"]["prompt"][:160],
                "summary": r["summary"],
                "has_ai_review": bool(r["ai_review"]),
            }
            for r in store.list()
        ]

    @app.get("/api/evaluations/{ident}", tags=["Legacy text checks"], deprecated=True)
    def detail(ident: str):
        return get(ident)

    @app.delete(
        "/api/evaluations/{ident}",
        status_code=204,
        tags=["Legacy text checks"],
        deprecated=True,
    )
    def remove(ident: str):
        if not store.delete(ident):
            raise HTTPException(404, "Evaluation not found")
        return Response(status_code=204)

    @app.get(
        "/api/evaluations/{ident}/export", tags=["Legacy text checks"], deprecated=True
    )
    def export(ident: str):
        return Response(
            json.dumps(get(ident), indent=2),
            media_type="application/json",
            headers={
                "Content-Disposition": f'attachment; filename="ai-eval-{ident}.json"'
            },
        )

    def review_enabled():
        return settings.live_api_enabled and bool(
            settings.openrouter_api_key.get_secret_value()
        )

    @app.get("/api/models")
    async def models():
        if not review_enabled():
            return {"enabled": False, "models": []}
        try:
            return {"enabled": True, "models": await provider.catalog()}
        except (httpx.HTTPError, ValueError, KeyError) as exc:
            raise HTTPException(
                502, "Could not load available reviewer models"
            ) from exc

    class EstimateInput(BaseModel):
        model_id: str = Field(max_length=200)
        budget_usd: float = Field(gt=0, le=5)

    @app.post(
        "/api/evaluations/{ident}/review-estimate",
        tags=["Legacy text checks"],
        deprecated=True,
    )
    async def estimate(ident: str, body: EstimateInput):
        result = get(ident)
        if not review_enabled():
            raise HTTPException(
                422, "Enable AI review and configure a backend API key first"
            )
        available = await models()
        model = next((m for m in available["models"] if m["id"] == body.model_id), None)
        if not model or not model["can_judge"]:
            raise HTTPException(422, "Choose a configured model with known pricing")
        data = EvaluationInput.model_validate(result["input"])
        request = reviewer.request_body(data, body.model_id, settings.max_output_tokens)
        bound = len(json.dumps(request).encode()) + 1024
        if bound + settings.max_output_tokens > model["context_length"]:
            raise HTTPException(
                422, "Input exceeds the model's conservative context bound"
            )
        cost = reviewer.reservation(model["pricing"], bound, settings.max_output_tokens)
        if cost > body.budget_usd:
            raise HTTPException(
                422, "Budget is below this review's conservative cost estimate"
            )
        return store.estimate(
            {
                "evaluation_id": ident,
                "model_id": body.model_id,
                "pricing": model["pricing"],
                "reserved_usd": cost,
                "budget_usd": body.budget_usd,
                "notice": "One AI review call. Your prompt, response and reference will be sent to the provider. Actual billing may differ.",
            }
        )

    class Approval(BaseModel):
        estimate_id: str
        approved: bool

    @app.post(
        "/api/evaluations/{ident}/ai-review",
        tags=["Legacy text checks"],
        deprecated=True,
    )
    async def review(ident: str, body: Approval):
        result = get(ident)
        if not body.approved or not review_enabled():
            raise HTTPException(422, "Explicit approval and enabled AI review required")
        try:
            estimate = store.claim(body.estimate_id)
        except KeyError:
            raise HTTPException(404, "Estimate not found") from None
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
        if estimate["evaluation_id"] != ident:
            raise HTTPException(422, "Estimate belongs to a different evaluation")
        if datetime.now(UTC) - datetime.fromisoformat(
            estimate["created_at"]
        ) > timedelta(minutes=15):
            raise HTTPException(409, "Estimate expired; request a fresh estimate")
        try:
            feedback = await reviewer.request_review(
                settings,
                EvaluationInput.model_validate(result["input"]),
                estimate["model_id"],
            )
        except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError):
            # An ambiguous or invalid response may still be billed. Do not retry or invent feedback.
            store.set_review(
                ident,
                {
                    "status": "error",
                    "reason": "AI review could not be completed or validated. No score was assigned.",
                    "cost_status": "unknown",
                    "reserved_usd": estimate["reserved_usd"],
                },
            )
            raise HTTPException(
                502, "AI review failed. Local checks are saved; billing may be unknown."
            ) from None
        return store.set_review(
            ident,
            {
                **feedback,
                "pricing_snapshot": estimate["pricing"],
                "reserved_usd": estimate["reserved_usd"],
            },
        )

    return app


app = create_app()
