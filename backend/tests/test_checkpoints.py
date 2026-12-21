import asyncio

from agentcrash.agents.openrouter import parse_arguments
from agentcrash.benchmark.loader import load_benchmark
from agentcrash.experiments.runner import run_case
from agentcrash.jobs.store import Store
from agentcrash.sandbox.tools import RetailSandbox


def test_partial_checkpoints_and_atomic_claim(tmp_path):
    snapshots = []
    result = asyncio.run(
        run_case(
            load_benchmark()[0],
            on_progress=lambda box: snapshots.append(len(box.events)),
        )
    )
    assert result["success"] and snapshots == list(range(1, len(result["events"]) + 1))
    store = Store(f"sqlite:///{tmp_path}/claim.db")
    r = store.create("estimate", {}, "estimated")
    assert store.claim(r["id"], "estimated", "consumed")
    assert not store.claim(r["id"], "estimated", "consumed")


def test_broken_tool_json_is_rejected():
    box = RetailSandbox(load_benchmark()[0])
    result = box.execute("issue_refund", parse_arguments("{broken"))
    assert result["error_class"] == "ValidationError"
    assert any(e["type"] == "TOOL_REJECTED" for e in box.events)
