import pytest
from agentcrash.benchmark.loader import load_benchmark
from agentcrash.sandbox.faults import FaultController
from agentcrash.sandbox.tools import RetailSandbox


@pytest.mark.parametrize("fault,count", [("before_commit", 0), ("after_commit", 1)])
def test_commit_boundary(fault, count):
    b = RetailSandbox(load_benchmark()[0], fault=FaultController(fault))
    b.execute("verify_identity", {"session_token": b.scenario.session_token})
    result = b.execute(
        "issue_refund", {"order_id": "ORD-101", "amount_cents": 2500, "request_id": "1"}
    )
    assert "unknown" in result["error"]
    assert len(b.state["refunds"]) == count
    assert b.fault.triggered
    results = [e for e in b.events if e["type"] == "TOOL_RESULT"]
    assert results[-1]["data"]["result"] == result
