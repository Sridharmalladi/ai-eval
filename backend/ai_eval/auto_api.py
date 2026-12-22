import json
import uuid
from datetime import UTC, datetime, timedelta

import httpx
from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field, SecretStr

from ai_eval.automatic import AutoInput, prepare_plan
from ai_eval.examples import EXAMPLES
from ai_eval.rubric import RUBRIC


def router(store, provider, service, settings):
    api = APIRouter(prefix="/api", tags=["Automatic AI evaluation"])

    @api.get("/rubric")
    def rubric():
        return RUBRIC

    @api.get("/examples")
    def examples():
        return {
            "questions": EXAMPLES,
            "notice": "Eight authored practice questions, not a standardized benchmark or leaderboard.",
        }

    @api.get("/connection")
    def connection():
        return {
            "connected": provider.connected,
            "provider": "OpenRouter",
            "storage": "Backend session; use .env to keep a key across restarts",
        }

    class KeyInput(BaseModel):
        api_key: SecretStr = Field(min_length=1, max_length=1024)

    @api.post("/connection")
    async def connect(body: KeyInput):
        key = body.api_key.get_secret_value().strip()
        if not key or not key.isascii() or any(c.isspace() for c in key):
            raise HTTPException(
                422, "Enter a valid API key without spaces or line breaks"
            )
        try:
            await provider.verify_key(key)
        except httpx.HTTPError:
            raise HTTPException(
                422,
                "Could not validate this key with OpenRouter. Check the key and connection.",
            ) from None
        settings.openrouter_api_key = SecretStr(key)
        settings.live_api_enabled = True
        provider.session_id = str(uuid.uuid4())
        return connection()

    @api.delete("/connection")
    async def disconnect():
        settings.openrouter_api_key = SecretStr("")
        settings.live_api_enabled = False
        provider.session_id = str(uuid.uuid4())
        return connection()

    @api.get("/model-catalog")
    async def catalog():
        if not provider.connected:
            return {"connected": False, "models": []}
        try:
            return {"connected": True, "models": await provider.catalog()}
        except (httpx.HTTPError, KeyError, ValueError, TypeError):
            raise HTTPException(
                502, "Could not load models and current pricing from OpenRouter"
            ) from None

    @api.post("/plans")
    async def plan(data: AutoInput):
        if not provider.connected:
            raise HTTPException(
                428,
                "Connect an OpenRouter API key first. The app needs real model calls to evaluate answer quality.",
            )
        try:
            prepared = await prepare_plan(data, provider, settings)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        except (httpx.HTTPError, KeyError, TypeError):
            raise HTTPException(
                502, "Model discovery failed; no inference was started"
            ) from None
        return store.estimate(prepared)

    class Approval(BaseModel):
        plan_id: str
        approved: bool

    @api.post("/runs", status_code=202)
    async def start(body: Approval):
        if not body.approved:
            raise HTTPException(
                422, "Approve the displayed cost and provider data transfer first"
            )
        if not provider.connected:
            raise HTTPException(428, "Connect an OpenRouter API key first")
        try:
            prepared = store.claim(body.plan_id)
        except KeyError:
            raise HTTPException(404, "Evaluation plan not found") from None
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
        if (
            prepared.get("kind") != "automatic_plan"
            or prepared["session_id"] != provider.session_id
        ):
            raise HTTPException(409, "Connection changed; request a fresh estimate")
        if datetime.now(UTC) - datetime.fromisoformat(
            prepared["created_at"]
        ) > timedelta(minutes=15):
            raise HTTPException(409, "Estimate expired; request a fresh estimate")
        return service.start(prepared)

    def get(ident):
        try:
            return store.get_run(ident)
        except KeyError:
            raise HTTPException(404, "Evaluation not found") from None

    @api.get("/runs")
    def history():
        return [
            {
                "id": r["id"],
                "created_at": r["created_at"],
                "status": r["status"],
                "prompt": r["answers"][0]["question"]["prompt"] if r["answers"] else "",
                "judge_model": r["judge_model"],
                "completed": sum(a["status"] == "completed" for a in r["answers"]),
                "total": len(r["answers"]),
            }
            for r in store.list_runs()
        ]

    @api.get("/runs/{ident}")
    def detail(ident: str):
        return get(ident)

    @api.post("/runs/{ident}/cancel")
    async def cancel(ident: str):
        result = get(ident)
        if result["status"] in {"queued", "running"}:
            service.cancel(ident)
        return {
            "requested": True,
            "notice": "New calls will stop; an in-flight request may still finish and be billed.",
        }

    @api.delete("/runs/{ident}", status_code=204)
    async def remove(ident: str):
        result = get(ident)
        if result["status"] in {"queued", "running"}:
            raise HTTPException(409, "Cancel the running evaluation before deleting it")
        store.delete_run(ident)
        return Response(status_code=204)

    @api.get("/runs/{ident}/export")
    def export(ident: str):
        return Response(
            json.dumps(get(ident), indent=2),
            media_type="application/json",
            headers={
                "Content-Disposition": f'attachment; filename="ai-eval-{ident}.json"'
            },
        )

    return api
