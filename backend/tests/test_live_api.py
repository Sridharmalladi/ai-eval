from agentcrash.config import Settings
from agentcrash.main import create_app
from fastapi.testclient import TestClient


def test_live_disabled_never_discovers_or_dispatches(tmp_path):
    with TestClient(
        create_app(
            Settings(_env_file=None, database_url=f"sqlite:///{tmp_path}/live.db")
        )
    ) as c:
        assert c.get("/api/models").json()["models"] == []
        assert (
            c.post(
                "/api/live/estimate",
                json={
                    "scenario_id": "retail.standard.001",
                    "model_id": "anything",
                    "budget_usd": 1,
                },
            ).status_code
            == 422
        )
        assert (
            c.post(
                "/api/live/run", json={"estimate_id": "missing", "approved": False}
            ).status_code
            == 422
        )
