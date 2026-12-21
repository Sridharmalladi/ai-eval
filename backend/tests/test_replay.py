import asyncio

from agentcrash.benchmark.loader import load_benchmark
from agentcrash.experiments.replay import replay_run
from agentcrash.experiments.runner import run_case


def test_single_factor_replay_and_control():
    async def check():
        baseline = await run_case(
            load_benchmark()[0], "scripted-naive-v1", "after_commit"
        )
        fixed = await replay_run(baseline, repeats=2)
        assert fixed["assessment"] == "supported_in_scripted_fixture"
        for pair in fixed["pairs"]:
            assert (
                pair["baseline"]["initial_hash"] == pair["intervention"]["initial_hash"]
            )
            assert pair["baseline"]["fault"] == pair["intervention"]["fault"]
        control = await replay_run(baseline, "control", 1)
        assert control["assessment"] == "inconclusive"
        recorded = await replay_run(baseline, "recorded", 1)
        assert (
            recorded["pairs"][0]["intervention"]["final_hash"] == baseline["final_hash"]
        )

    asyncio.run(check())
