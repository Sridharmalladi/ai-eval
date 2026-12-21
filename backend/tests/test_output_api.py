from ai_eval.config import Settings
from ai_eval.main import create_app
from fastapi.testclient import TestClient


def test_evaluate_save_export_delete(tmp_path):
    with TestClient(
        create_app(
            Settings(_env_file=None, database_url=f"sqlite:///{tmp_path}/eval.db")
        )
    ) as c:
        response = c.post(
            "/api/evaluations",
            json={"prompt": "Capital?", "response": "Paris", "reference": "Paris"},
        )
        assert response.status_code == 201
        result = response.json()
        assert result["summary"]["passed"] == 1
        ident = result["id"]
        assert c.get("/api/evaluations").json()[0]["id"] == ident
        assert c.get(f"/api/evaluations/{ident}").json()["input"]["response"] == "Paris"
        assert (
            c.get(f"/api/evaluations/{ident}/export").json()["evaluator_version"]
            == "text-checks-v1"
        )
        assert c.delete(f"/api/evaluations/{ident}").status_code == 204
        assert c.get(f"/api/evaluations/{ident}").status_code == 404


def test_validation_and_disabled_review(tmp_path):
    with TestClient(
        create_app(
            Settings(_env_file=None, database_url=f"sqlite:///{tmp_path}/eval.db")
        )
    ) as c:
        assert (
            c.post(
                "/api/evaluations", json={"prompt": "", "response": "abc"}
            ).status_code
            == 422
        )
        assert c.get("/api/models").json()["enabled"] is False
        assert "openrouter_api_key" not in c.get("/api/health").text
