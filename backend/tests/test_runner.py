import asyncio

from agentcrash.benchmark.loader import load_benchmark
from agentcrash.experiments.runner import run_case


def test_runner_matrix_and_evidence():
    case = load_benchmark()[0]
    safe = asyncio.run(run_case(case, fault="after_commit"))
    naive = asyncio.run(
        run_case(case, config="scripted-naive-v1", fault="after_commit")
    )
    assert safe["success"] and not naive["success"]
    assert safe["initial_hash"] == naive["initial_hash"]
    assert any(
        g["evidence_event_ids"] for g in naive["grades"] if g["result"] == "fail"
    )
    assert not any(
        "status" in e["data"].get("result", {})
        for e in naive["events"]
        if e["type"] == "TOOL_RESULT"
        and e["data"]["result"].get("error_class") == "timeout"
    )


def test_all_healthy_cases():
    for case in load_benchmark():
        assert asyncio.run(run_case(case))["success"], case.id
