import json
import socket

import httpx
import pytest
from ai_eval.config import Settings
from ai_eval.main import create_app
from fastapi.testclient import TestClient


def feedback():
    return {
        "summary": "Direct and clear.",
        "criteria": [
            {
                "criterion": name,
                "status": "assessed",
                "score": 4,
                "reason": "Direct answer.",
                "evidence": "Paris",
            }
            for name in ["relevance", "instructions", "clarity"]
        ]
        + [
            {
                "criterion": "reference_alignment",
                "status": "not_assessed",
                "score": None,
                "reason": "No reference.",
                "evidence": "",
            }
        ],
        "suggestions": [],
    }


@pytest.mark.parametrize("malformed", [False, True])
def test_priced_ai_review_requires_approval_and_saves_separate_feedback(
    tmp_path, monkeypatch, malformed
):
    original = httpx.AsyncClient
    inference = []

    def handler(request):
        if request.url.path.endswith("/models"):
            return httpx.Response(
                200,
                json={
                    "data": [
                        {
                            "id": "mock/reviewer",
                            "supported_parameters": ["response_format"],
                            "context_length": 100000,
                            "pricing": {"prompt": "0.000001", "completion": "0.000001"},
                        }
                    ]
                },
            )
        inference.append(request)
        assert request.headers["authorization"] == "Bearer test-key-never-export"
        return httpx.Response(
            200,
            json={
                "model": "mock/reviewer",
                "provider": "mock",
                "usage": {"cost": 0.001},
                "choices": [
                    {
                        "message": {
                            "content": "broken" if malformed else json.dumps(feedback())
                        }
                    }
                ],
            },
        )

    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda *a, **kw: original(*a, **kw, transport=httpx.MockTransport(handler)),
    )
    settings = Settings(
        _env_file=None,
        database_url=f"sqlite:///{tmp_path}/review.db",
        live_api_enabled=True,
        openrouter_api_key="test-key-never-export",
        live_model_allowlist="mock/reviewer",
    )
    with TestClient(create_app(settings)) as c:
        result = c.post(
            "/api/evaluations", json={"prompt": "Capital?", "response": "Paris"}
        ).json()
        ident = result["id"]
        estimate = c.post(
            f"/api/evaluations/{ident}/review-estimate",
            json={"model_id": "mock/reviewer", "budget_usd": 0.25},
        )
        assert estimate.status_code == 200
        assert not inference
        approval = {"estimate_id": estimate.json()["id"], "approved": False}
        assert (
            c.post(f"/api/evaluations/{ident}/ai-review", json=approval).status_code
            == 422
        )
        approval["approved"] = True
        reviewed = c.post(f"/api/evaluations/{ident}/ai-review", json=approval)
        if malformed:
            assert reviewed.status_code == 502
            saved = c.get(f"/api/evaluations/{ident}").json()
            assert saved["checks"] == result["checks"]
            assert saved["ai_review"]["status"] == "error"
            assert "feedback" not in saved["ai_review"]
        else:
            assert reviewed.status_code == 200
            assert reviewed.json()["checks"] == result["checks"]
            assert reviewed.json()["ai_review"]["feedback"]["criteria"][0]["score"] == 4
        assert len(inference) == 1
        assert (
            c.post(f"/api/evaluations/{ident}/ai-review", json=approval).status_code
            == 409
        )
        assert (
            "test-key-never-export"
            not in c.get(f"/api/evaluations/{ident}/export").text
        )


def test_local_evaluation_never_needs_network(tmp_path, monkeypatch):
    def deny(*args, **kwargs):
        raise AssertionError("Unexpected network request")

    monkeypatch.setattr(socket.socket, "connect", deny)
    settings = Settings(_env_file=None, database_url=f"sqlite:///{tmp_path}/offline.db")
    with TestClient(create_app(settings)) as c:
        result = c.post(
            "/api/evaluations", json={"prompt": "Say hello", "response": "Hello!"}
        )
        assert result.status_code == 201
        assert c.get("/api/models").json()["enabled"] is False
    with TestClient(create_app(settings)) as c:
        assert len(c.get("/api/evaluations").json()) == 1
