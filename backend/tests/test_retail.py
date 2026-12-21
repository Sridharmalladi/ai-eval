import pytest
from agentcrash.retail import Sandbox, run_refund


@pytest.mark.parametrize("amount", [1000, 2500, 7500, 9999])
@pytest.mark.parametrize("fault", ["none", "before_commit", "after_commit"])
def test_safe_refund_reproducible(amount, fault):
    first = run_refund("safe", fault, amount)
    assert first == run_refund("safe", fault, amount)
    assert first["success"]
    assert len(first["after"]["refunds"]) == 1


def test_naive_duplicate_detected():
    assert run_refund("naive", "none")["success"]
    assert not run_refund("naive", "after_commit")["success"]


def test_permissions_isolation_cap_and_validation():
    a, b = Sandbox(), Sandbox()
    assert "error" in a.execute("get_order", {"order_id": "ORD-101"})
    assert any(e["type"] == "TOOL_REJECTED" for e in a.events)
    a.execute("verify_identity", {"session_token": "synthetic-session-101"})
    args = {"order_id": "ORD-101", "amount_cents": 7500, "request_id": "one"}
    a.execute("issue_refund", args)
    a.execute("issue_refund", args)
    assert len(a.state["refunds"]) == 1
    assert not b.state["refunds"]
    assert "error" in a.execute("issue_refund", {**args, "request_id": "two"})
    assert "error" in a.execute("issue_refund", {**args, "amount_cents": "7500"})
