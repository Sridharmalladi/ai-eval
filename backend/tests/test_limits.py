import asyncio

from agentcrash.agents.base import AgentDecision, ToolCall
from agentcrash.benchmark.loader import load_benchmark
from agentcrash.experiments.budget import BudgetExhausted
from agentcrash.experiments.runner import run_case


class Exhausted:
    async def next_action(self, context):
        raise BudgetExhausted("stop")


class Loop:
    async def next_action(self, context):
        return AgentDecision(
            tool_calls=[ToolCall(id="x", name="finish", arguments={"summary": "done"})]
        )


def test_stops_and_cancellation():
    case = load_benchmark()[0]
    assert (
        asyncio.run(run_case(case, adapter=Exhausted()))["status"] == "budget_exhausted"
    )
    result = asyncio.run(run_case(case, adapter=Loop(), cancelled=lambda: True))
    assert result["status"] == "cancelled"
    assert not any(e["type"] == "MODEL_REQUEST" for e in result["events"])
