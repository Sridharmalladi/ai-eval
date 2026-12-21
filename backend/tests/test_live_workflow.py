import time

import httpx
from agentcrash.config import Settings
from agentcrash.main import create_app
from fastapi.testclient import TestClient


def test_mocked_priced_approved_live_workflow(tmp_path, monkeypatch):
    original = httpx.AsyncClient
    calls = []

    def handler(request):
        calls.append(request.url.path)
        if request.url.path.endswith("/models"):
            return httpx.Response(
                200,
                json={
                    "data": [
                        {
                            "id": "mock/model",
                            "supported_parameters": ["tools"],
                            "pricing": {"prompt": "0.000001", "completion": "0.000001"},
                        }
                    ]
                },
            )
        return httpx.Response(
            200,
            json={
                "model": "mock/model",
                "provider": "mock",
                "usage": {"cost": 0.001},
                "choices": [
                    {
                        "message": {
                            "content": "Task intentionally left incomplete in this HTTP fixture."
                        }
                    }
                ],
            },
        )

    def client(*args, **kwargs):
        return original(*args, **kwargs, transport=httpx.MockTransport(handler))

    monkeypatch.setattr(httpx, "AsyncClient", client)
    settings = Settings(
        _env_file=None,
        database_url=f"sqlite:///{tmp_path}/live.db",
        live_api_enabled=True,
        openrouter_api_key="unique-test-secret",
        live_model_allowlist="mock/model",
    )
    with TestClient(create_app(settings)) as c:
        estimate = c.post(
            "/api/live/estimate",
            json={
                "scenario_id": "retail.standard.001",
                "model_id": "mock/model",
                "budget_usd": 1,
            },
        )
        assert estimate.status_code == 200
        assert not any(p.endswith("/chat/completions") for p in calls)
        approval = {"estimate_id": estimate.json()["id"], "approved": True}
        response = c.post("/api/live/run", json=approval)
        assert response.status_code == 202
        assert c.post("/api/live/run", json=approval).status_code == 409
        exp = response.json()["id"]
        for _ in range(100):
            if c.get(f"/api/experiments/{exp}").json()["status"] == "completed":
                break
            time.sleep(0.01)
        run = c.get(f"/api/experiments/{exp}/runs").json()["items"][0]
        assert run["payload"]["mode"] == "live"
        assert run["payload"]["quality"] == "fail"
        assert run["payload"]["cost"] == 0.001
        exported = c.get(f"/api/experiments/{exp}/export").text
        assert "unique-test-secret" not in exported
