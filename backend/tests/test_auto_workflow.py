import json
import time

import httpx
import pytest
from ai_eval.config import Settings
from ai_eval.main import create_app
from fastapi.testclient import TestClient


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    original = httpx.AsyncClient
    calls = []

    def handler(request):
        if request.url.path.endswith("/key"):
            return httpx.Response(200, json={"data": {"limit_remaining": 1}})
        if request.url.path.endswith("/models"):
            return httpx.Response(
                200,
                json={
                    "data": [
                        {
                            "id": name,
                            "name": name,
                            "context_length": 200000,
                            "architecture": {
                                "input_modalities": ["text"],
                                "output_modalities": ["text"],
                            },
                            "supported_parameters": [
                                "response_format",
                                "structured_outputs",
                            ],
                            "pricing": {
                                "prompt": "0.0000001",
                                "completion": "0.0000001",
                            },
                        }
                        for name in ["mock/a", "mock/b", "mock/judge", "mock/broken"]
                    ]
                },
            )
        body = json.loads(request.content)
        calls.append(body)
        if body["model"] == "mock/judge":
            data = json.loads(body["messages"][-1]["content"])
            answer = data["answer"]
            good = "$18" in answer
            content = json.dumps(
                {
                    "summary": "Correct answer." if good else "The total is wrong.",
                    "criteria": [
                        {
                            "criterion": name,
                            "score": 4 if good else 1,
                            "reason": "Checked against the question.",
                            "evidence": answer,
                        }
                        for name in [
                            "correctness",
                            "relevance",
                            "completeness",
                            "clarity",
                            "instruction_following",
                        ]
                    ],
                    "suggestions": [],
                }
            )
        else:
            content = (
                "The total is $18."
                if body["model"] == "mock/a"
                else "The total is $17."
            )
        if body["model"] == "mock/judge" and "INVALID_JUDGE" in json.dumps(
            body["messages"]
        ):
            content = "broken-json"
        if body["model"] == "mock/broken":
            return httpx.Response(503, json={"error": {"message": "unavailable"}})
        return httpx.Response(
            200,
            json={
                "id": "generation-test",
                "model": body["model"],
                "provider": "mock-provider",
                "usage": {"cost": 0.0001},
                "choices": [{"finish_reason": "stop", "message": {"content": content}}],
            },
        )

    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda *a, **kw: original(*a, **kw, transport=httpx.MockTransport(handler)),
    )
    settings = Settings(_env_file=None, database_url=f"sqlite:///{tmp_path}/auto.db")
    with TestClient(create_app(settings)) as client:
        yield client, calls


def wait(client, ident):
    for _ in range(200):
        result = client.get(f"/api/runs/{ident}").json()
        if result["status"] not in {"queued", "running"}:
            return result
        time.sleep(0.01)
    raise AssertionError("Run did not finish")


def connect(client):
    response = client.post("/api/connection", json={"api_key": "test-key-private"})
    assert response.status_code == 200
    assert "test-key-private" not in response.text


def test_question_only_generates_and_evaluates_two_models(workspace):
    client, calls = workspace
    connect(client)
    body = {
        "prompt": "Calculate 4 times 3 plus 3 times 2.",
        "reference": "The reference-only expected total is $18.",
        "source_models": ["mock/a", "mock/b"],
        "judge_model": "mock/judge",
    }
    plan = client.post("/api/plans", json=body)
    assert plan.status_code == 200
    assert plan.json()["model_calls"] == 4
    assert calls == []
    response = client.post(
        "/api/runs", json={"plan_id": plan.json()["id"], "approved": True}
    )
    assert response.status_code == 202
    result = wait(client, response.json()["id"])
    assert result["status"] == "completed"
    assert len(result["answers"]) == 2
    assert result["answers"][0]["grade"]["aggregate"]["assessed"] == 5
    assert result["answers"][0]["grade"]["aggregate"]["score"] == 4
    assert result["answers"][1]["grade"]["aggregate"]["score"] == 1
    for call in calls:
        text = json.dumps(call["messages"])
        if call["model"] != "mock/judge":
            assert "reference-only" not in text
        else:
            assert "mock/a" not in text and "mock/b" not in text
    assert "test-key-private" not in client.get(f"/api/runs/{result['id']}/export").text
    assert (
        client.post(
            "/api/runs", json={"plan_id": plan.json()["id"], "approved": True}
        ).status_code
        == 409
    )


def test_pasted_answer_uses_default_criteria_without_manual_requirements(workspace):
    client, calls = workspace
    connect(client)
    plan = client.post(
        "/api/plans",
        json={
            "mode": "paste",
            "prompt": "What is the total?",
            "response": "The total is $18.",
            "judge_model": "mock/judge",
        },
    ).json()
    response = client.post("/api/runs", json={"plan_id": plan["id"], "approved": True})
    result = wait(client, response.json()["id"])
    assert result["answers"][0]["grade"]["aggregate"]["total"] == 5
    assert len(calls) == 1


def test_disabled_unknown_models_self_judging_and_budget_are_blocked(workspace):
    client, calls = workspace
    body = {
        "prompt": "Question",
        "source_models": ["mock/a"],
        "judge_model": "mock/judge",
    }
    assert client.post("/api/plans", json=body).status_code == 428
    connect(client)
    assert (
        client.post("/api/plans", json={**body, "judge_model": "mock/a"}).status_code
        == 422
    )
    assert (
        client.post(
            "/api/plans", json={**body, "source_models": ["unknown"]}
        ).status_code
        == 422
    )
    assert (
        client.post("/api/plans", json={**body, "budget_usd": 0.00000001}).status_code
        == 422
    )
    assert calls == []


def test_provider_error_preserves_other_models_and_never_creates_a_score(workspace):
    client, _ = workspace
    connect(client)
    plan = client.post(
        "/api/plans",
        json={
            "prompt": "Question",
            "source_models": ["mock/a", "mock/broken"],
            "judge_model": "mock/judge",
        },
    ).json()
    result = client.post(
        "/api/runs", json={"plan_id": plan["id"], "approved": True}
    ).json()
    result = wait(client, result["id"])
    assert result["status"] == "partial"
    assert result["answers"][1]["status"] == "error"
    assert result["answers"][1]["grade"] is None
    assert "unavailable" in result["answers"][1]["error"].lower()


def test_practice_set_supplies_questions_references_and_criteria(workspace):
    client, calls = workspace
    connect(client)
    prepared = client.post(
        "/api/plans",
        json={
            "practice_set": True,
            "source_models": ["mock/a"],
            "judge_model": "mock/judge",
        },
    )
    assert prepared.status_code == 200
    assert prepared.json()["model_calls"] == 16
    result = client.post(
        "/api/runs", json={"plan_id": prepared.json()["id"], "approved": True}
    ).json()
    result = wait(client, result["id"])
    assert len({a["question"]["id"] for a in result["answers"]}) == 8
    assert all(a["question"]["reference"] for a in result["answers"])
    assert all(a["grade"]["aggregate"]["assessed"] == 5 for a in result["answers"])
    assert len(calls) == 16


def test_invalid_judge_keeps_answer_without_inventing_a_score(workspace):
    client, _ = workspace
    connect(client)
    prepared = client.post(
        "/api/plans",
        json={
            "prompt": "INVALID_JUDGE",
            "source_models": ["mock/a"],
            "judge_model": "mock/judge",
        },
    ).json()
    result = client.post(
        "/api/runs", json={"plan_id": prepared["id"], "approved": True}
    ).json()
    result = wait(client, result["id"])
    assert result["status"] == "error"
    assert result["answers"][0]["answer"] == "The total is $18."
    assert result["answers"][0]["grade"] is None
    assert result["cost"]["complete"] is True


def test_cancel_stops_new_calls_and_preserves_completed_answer(workspace, monkeypatch):
    import asyncio

    from ai_eval.provider import Provider

    client, calls = workspace
    connect(client)
    original = Provider.complete

    async def slow(self, body):
        await asyncio.sleep(0.05)
        return await original(self, body)

    monkeypatch.setattr(Provider, "complete", slow)
    prepared = client.post(
        "/api/plans",
        json={
            "prompt": "Question",
            "source_models": ["mock/a", "mock/b"],
            "judge_model": "mock/judge",
        },
    ).json()
    started = client.post(
        "/api/runs", json={"plan_id": prepared["id"], "approved": True}
    ).json()
    assert client.delete(f"/api/runs/{started['id']}").status_code == 409
    client.post(f"/api/runs/{started['id']}/cancel")
    result = wait(client, started["id"])
    assert result["status"] == "cancelled"
    assert len(calls) <= 1
    assert all(a["grade"] is None for a in result["answers"])


def test_connection_validation_never_echoes_secret_input(workspace):
    client, _ = workspace
    secret = "private-key-" * 200
    response = client.post("/api/connection", json={"api_key": secret})
    assert response.status_code == 422
    assert secret not in response.text


def test_disconnect_invalidates_outstanding_plans(workspace):
    client, calls = workspace
    connect(client)
    prepared = client.post(
        "/api/plans",
        json={
            "prompt": "Question",
            "source_models": ["mock/a"],
            "judge_model": "mock/judge",
        },
    ).json()
    client.delete("/api/connection")
    assert (
        client.post(
            "/api/runs", json={"plan_id": prepared["id"], "approved": True}
        ).status_code
        == 428
    )
    connect(client)
    assert (
        client.post(
            "/api/runs", json={"plan_id": prepared["id"], "approved": True}
        ).status_code
        == 409
    )
    assert calls == []


def test_disconnect_during_reservation_prevents_dispatch(workspace, monkeypatch):
    from ai_eval.budget import Budget

    client, calls = workspace
    connect(client)
    prepared = client.post(
        "/api/plans",
        json={
            "prompt": "Question",
            "source_models": ["mock/a"],
            "judge_model": "mock/judge",
        },
    ).json()
    original = Budget.reserve

    async def reserve_then_disconnect(self, amount):
        value = await original(self, amount)
        client.app.state.service.provider.settings.live_api_enabled = False
        return value

    monkeypatch.setattr(Budget, "reserve", reserve_then_disconnect)
    started = client.post(
        "/api/runs", json={"plan_id": prepared["id"], "approved": True}
    ).json()
    result = wait(client, started["id"])
    assert result["status"] == "cancelled"
    assert calls == []
    assert result["cost"]["accounted_usd"] == 0


@pytest.mark.parametrize(
    "invalid", ["key with spaces", "key\nwith-newline", "emoji-🔑"]
)
def test_invalid_header_characters_are_rejected_without_disclosing_key(
    workspace, invalid
):
    client, calls = workspace
    response = client.post("/api/connection", json={"api_key": invalid})
    assert response.status_code == 422
    assert invalid not in response.text
    assert calls == []
