import asyncio

import httpx
import pytest
from agentcrash.agents.base import AgentContext
from agentcrash.agents.openrouter import OpenRouterAgent
from agentcrash.experiments.budget import Budget, BudgetExhausted


def test_concurrent_budget():
    async def check():
        budget = Budget(1)
        results = await asyncio.gather(
            budget.reserve(0.6), budget.reserve(0.6), return_exceptions=True
        )
        assert sum(isinstance(r, BudgetExhausted) for r in results) == 1

    asyncio.run(check())


def test_mock_native_tool_call():
    async def check():
        def handler(request):
            assert request.headers["authorization"] == "Bearer test"
            return httpx.Response(
                200,
                json={
                    "model": "test/model",
                    "provider": "test",
                    "usage": {"cost": 0.001},
                    "choices": [
                        {
                            "message": {
                                "tool_calls": [
                                    {
                                        "id": "c1",
                                        "function": {
                                            "name": "verify_identity",
                                            "arguments": '{"session_token":"synthetic-session-101"}',
                                        },
                                    }
                                ]
                            }
                        }
                    ],
                },
            )

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            a = OpenRouterAgent(
                "test/model",
                "test",
                Budget(1),
                {"prompt": ".000001", "completion": ".000001"},
                enabled=True,
                allowlist=["test/model"],
                client=client,
            )
            result = await a.next_action(
                AgentContext(messages=[{"role": "user", "content": "refund"}], tools=[])
            )
            assert result.tool_calls[0].name == "verify_identity"
            assert result.metadata["provider"] == "test"

    asyncio.run(check())
    with pytest.raises(ValueError):
        OpenRouterAgent("test", "", Budget(0), {}, enabled=False)
