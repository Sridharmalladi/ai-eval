from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from agentcrash.benchmark.loader import load_benchmark
from agentcrash.config import Settings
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

    return app


app = create_app()
