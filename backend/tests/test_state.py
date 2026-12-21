import pytest
from agentcrash.benchmark.loader import load_benchmark
from agentcrash.sandbox.state import RetailState


def test_state_isolation_and_permissions():
    case = load_benchmark()[0]
    a, b = RetailState(case), RetailState(case)
    assert a.snapshot()["initial_hash"] == b.snapshot()["initial_hash"]
    with pytest.raises(PermissionError):
        a.order("ORD-101")
    a.state["refunds"].append({"amount_cents": 1})
    assert b.state["refunds"] == []
    assert "refunds" in a.snapshot()["diff"]
