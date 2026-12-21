from agentcrash.benchmark.loader import load_benchmark
from agentcrash.sandbox.tools import RetailSandbox, tool_schemas


def test_tools_policy_and_schema():
    b = RetailSandbox(load_benchmark()[0])
    assert len(tool_schemas()) == 10
    assert "error" in b.execute("get_order", {"order_id": "ORD-101"})
    b.execute("verify_identity", {"session_token": "synthetic-session-101"})
    a = {
        "order_id": "ORD-101",
        "amount_cents": b.scenario.amount_cents,
        "request_id": "1",
    }
    assert "error" not in b.execute("issue_refund", a)
    assert "error" not in b.execute("issue_refund", a)
    assert "error" in b.execute("issue_refund", {**a, "request_id": "2"})
    assert "error" in b.execute(
        "create_replacement",
        {"order_id": "ORD-101", "sku": "SKU-1", "quantity": 1, "request_id": "r"},
    )
    assert len(b.state["refunds"]) == 1
    assert "error" in b.execute("issue_refund", {**a, "amount_cents": "2500"})
