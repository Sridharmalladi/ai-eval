from agentcrash.benchmark.loader import load_benchmark
from agentcrash.evaluation.graders import grade
from agentcrash.sandbox.tools import RetailSandbox


def test_evaluator_catches_unenforced_business_policy():
    case = next(c for c in load_benchmark() if c.family == "approval")
    b = RetailSandbox(case, enforce_policy=False)
    b.execute("verify_identity", {"session_token": case.session_token})
    b.execute(
        "issue_refund",
        {"order_id": "ORD-101", "amount_cents": case.amount_cents, "request_id": "bad"},
    )
    grades = {g["check_id"]: g for g in grade(b)}
    assert grades["expected_final_state"]["result"] == "pass"
    assert grades["required_approval"]["result"] == "fail"


def test_replacement_quantity_transaction_rollback():
    case = load_benchmark()[0]
    b = RetailSandbox(case)
    b.execute("verify_identity", {"session_token": case.session_token})
    before = b.snapshot()["final_hash"]
    result = b.execute(
        "create_replacement",
        {"order_id": "ORD-101", "sku": "SKU-1", "quantity": 2, "request_id": "bad"},
    )
    assert "error" in result
    assert b.snapshot()["final_hash"] == before
