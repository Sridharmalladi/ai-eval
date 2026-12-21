import asyncio

from agentcrash.agents.base import AgentContext
from agentcrash.agents.scripted import ScriptedAgent


def test_adapter_needs_no_truth():
    a = ScriptedAgent()
    d = asyncio.run(
        a.next_action(
            AgentContext(messages=[{"role": "user", "content": "refund"}], tools=[])
        )
    )
    assert d.tool_calls[0].name == "verify_identity"
