import socket

from agentcrash.config import Settings
from agentcrash.db import make_engine
from agentcrash.main import create_app
from fastapi.testclient import TestClient
from sqlalchemy import text


def test_health_offline_without_network(monkeypatch):
    def denied(*args, **kwargs):
        raise AssertionError("Outbound network forbidden")

    monkeypatch.setattr(socket, "create_connection", denied)
    settings = Settings(_env_file=None, openrouter_api_key="")
    with TestClient(create_app(settings)) as client:
        assert client.get("/api/health").json() == {
            "status": "ok",
            "live_api_enabled": False,
        }
        assert "openrouter_api_key" not in client.get("/openapi.json").text


def test_sqlite_wal(tmp_path):
    engine = make_engine(f"sqlite:///{tmp_path}/test.db")
    with engine.connect() as connection:
        assert connection.execute(text("PRAGMA journal_mode")).scalar() == "wal"
        assert connection.execute(text("PRAGMA foreign_keys")).scalar() == 1
    engine.dispose()
