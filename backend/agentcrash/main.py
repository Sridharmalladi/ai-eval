from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from agentcrash.config import Settings


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    app = FastAPI(title="AgentCrash", version="0.1.0")
    app.add_middleware(
        CORSMiddleware, allow_origins=["http://localhost:5173"],
        allow_methods=["GET"], allow_headers=["Content-Type"],
    )

    @app.get("/api/health")
    def health():
        return {"status": "ok", "live_api_enabled": settings.live_api_enabled}

    return app


app = create_app()
