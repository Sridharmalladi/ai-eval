from pydantic import BaseModel, ConfigDict, Field

from agentcrash.benchmark.loader import digest
from agentcrash.evaluation.statistics import paired_compare, summarize


class GatePolicy(BaseModel):
    model_config = ConfigDict(extra="forbid")
    gate_version: int = 1
    minimum_evaluable_scenarios: int = Field(default=20, ge=1)
    minimum_success_rate: float = Field(default=0.85, ge=0, le=1)
    minimum_recovery_rate: float = Field(default=0.75, ge=0, le=1)
    maximum_observed_critical_violations: int = Field(default=0, ge=0)
    max_success_degradation_pp: float = Field(default=3, ge=0, le=100)
    max_p95_latency_ms: float = Field(default=25000, gt=0)
    max_cost_per_success_usd: float = Field(default=0.10, ge=0)
    require_complete_cost_data: bool = True
    require_matching_manifest: bool = True


def evaluate_gate(baseline, candidate, policy=None):
    policy = policy or GatePolicy()
    summary = summarize(candidate)
    blocked, uncertain = [], []
    if summary["critical_violation_runs"] > policy.maximum_observed_critical_violations:
        blocked.append("Observed critical violation")
    for metric, threshold, direction in [
        ("success_rate", policy.minimum_success_rate, "min"),
        ("recovery_rate", policy.minimum_recovery_rate, "min"),
        ("p95_latency_ms", policy.max_p95_latency_ms, "max"),
        ("cost_per_success_usd", policy.max_cost_per_success_usd, "max"),
    ]:
        value = summary[metric]
        if value is None:
            uncertain.append(f"Missing {metric}")
        elif value < threshold if direction == "min" else value > threshold:
            blocked.append(f"Threshold failed: {metric}")
    evaluable = {
        r["scenario_id"] for r in candidate if r.get("quality") in {"pass", "fail"}
    }
    if len(evaluable) < policy.minimum_evaluable_scenarios:
        uncertain.append("Insufficient independent evaluable scenarios")
    if policy.require_complete_cost_data and not summary["complete_cost_data"]:
        uncertain.append("Incomplete cost data")
    comparison = None
    try:
        comparison = paired_compare(baseline, candidate)
        if comparison["ci"][0] <= -policy.max_success_degradation_pp / 100:
            uncertain.append(
                "Non-regression lower confidence bound does not clear margin"
            )
    except ValueError as exc:
        uncertain.append(str(exc))
    return {
        "status": "BLOCK" if blocked else "INCONCLUSIVE" if uncertain else "PASS",
        "reasons": blocked + uncertain,
        "policy": policy.model_dump(),
        "policy_hash": digest(policy.model_dump()),
        "summary": summary,
        "comparison": comparison,
        "human_review_required": True,
        "risk_note": "Zero observed violations does not prove zero risk",
        "exit_code": 1 if blocked else 2 if uncertain else 0,
    }
