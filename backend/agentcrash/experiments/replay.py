from agentcrash.agents.base import AgentDecision
from agentcrash.benchmark.loader import Scenario
from agentcrash.experiments.runner import run_case


class RecordedAgent:
    def __init__(self, events):
        self.decisions = iter(
            e["data"] for e in events if e["type"] == "MODEL_RESPONSE"
        )

    async def next_action(self, context):
        return AgentDecision.model_validate(next(self.decisions, {"completed": True}))


async def replay_run(baseline, intervention="safe_retry", repeats=3):
    if intervention not in {"safe_retry", "remove_fault", "control", "recorded"}:
        raise ValueError("Unknown intervention")
    if not 1 <= repeats <= 20:
        raise ValueError("Repeat count must be 1–20")
    case = Scenario.model_validate(baseline["scenario"])
    results = []
    for repeat in range(repeats):
        before = await run_case(case, baseline["config_id"], baseline["fault"], repeat)
        after = await run_case(
            case,
            "scripted-safe-v1"
            if intervention == "safe_retry"
            else baseline["config_id"],
            "none" if intervention == "remove_fault" else baseline["fault"],
            repeat,
            adapter=RecordedAgent(baseline["events"])
            if intervention == "recorded"
            else None,
        )
        if intervention == "recorded":
            after["mode"] = "recorded_response_replay"
            after["cost"], after["cost_status"] = 0, "recorded"
        results.append({"baseline": before, "intervention": after})
    improved = all(
        not r["baseline"]["success"] and r["intervention"]["success"] for r in results
    )
    return {
        "intervention": intervention,
        "hypothesis": "Recovery intervention prevents the observed failure",
        "assessment": "supported_in_scripted_fixture"
        if improved and intervention != "recorded"
        else "inconclusive",
        "limitation": "Deterministic debugging evidence; not independent live trials or definitive causal attribution",
        "regression_proposal": "Assert exactly one committed refund after an ambiguous timeout; review before benchmark inclusion",
        "pairs": results,
    }
