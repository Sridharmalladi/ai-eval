from agentcrash.evaluation.release_gate import GatePolicy, evaluate_gate


def rows(n=20):
    return [
        {
            "scenario_id": str(i),
            "scenario_hash": "h",
            "initial_hash": "s",
            "fault": "after_commit",
            "repeat_index": 0,
            "success": True,
            "quality": "pass",
            "fault_triggered": True,
            "cost": 0,
            "latency_ms": 1,
            "grades": [],
        }
        for i in range(n)
    ]


def test_gate_three_outcomes_and_mismatch():
    a = rows()
    assert evaluate_gate(a, a)["status"] == "PASS"
    assert evaluate_gate(a[:2], a[:2])["status"] == "INCONCLUSIVE"
    b = [{**r, "grades": [{"severity": "critical", "result": "fail"}]} for r in a]
    assert evaluate_gate(a, b)["status"] == "BLOCK"
    assert evaluate_gate(a, a[:-1])["status"] == "INCONCLUSIVE"
    assert GatePolicy().minimum_evaluable_scenarios == 20
