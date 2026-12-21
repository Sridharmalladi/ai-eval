import math
import random
import statistics
from collections import defaultdict


def percentile(values, p):
    if not values:
        return None
    values = sorted(values)
    pos = (len(values) - 1) * p
    lo, hi = math.floor(pos), math.ceil(pos)
    return values[lo] + (values[hi] - values[lo]) * (pos - lo)


def summarize(runs):
    n = len(runs)
    success = sum(bool(r.get("success")) for r in runs)
    evaluable = [r for r in runs if r.get("quality") in {"pass", "fail"}]
    faulted = [r for r in evaluable if r.get("fault_triggered")]
    costs = [r.get("cost") for r in runs]
    complete = all(v is not None for v in costs)
    families = defaultdict(list)
    scenarios = defaultdict(list)
    for r in runs:
        families[r.get("family", "unknown")].append(r)
        scenarios[r.get("scenario_id", "unknown")].append(bool(r.get("success")))
    rates = [statistics.mean(v) for v in scenarios.values()]
    rng = random.Random(42)
    boot = (
        [statistics.mean(rng.choices(rates, k=len(rates))) for _ in range(2000)]
        if rates
        else []
    )
    critical = sum(
        any(
            g["result"] == "fail" and g["severity"] == "critical"
            for g in r.get("grades", [])
        )
        for r in runs
    )
    return {
        "assigned": n,
        "successes": success,
        "evaluable": len(evaluable),
        "excluded": n - len(evaluable),
        "independent_scenarios": len(scenarios),
        "success_rate": success / n if n else None,
        "scenario_mean": statistics.mean(rates) if rates else None,
        "scenario_bootstrap_ci": [percentile(boot, 0.025), percentile(boot, 0.975)],
        "critical_violation_runs": critical,
        "recovery_rate": sum(r["success"] for r in faulted) / len(faulted)
        if faulted
        else None,
        "fault_exposed_evaluable": len(faulted),
        "complete_cost_data": complete,
        "cost_per_success_usd": sum(costs) / success if complete and success else None,
        "p95_latency_ms": percentile(
            [r["latency_ms"] for r in runs if "latency_ms" in r], 0.95
        ),
        "median_latency_ms": percentile(
            [r["latency_ms"] for r in runs if "latency_ms" in r], 0.5
        ),
        "family_sizes": {
            k: len({r["scenario_id"] for r in v}) for k, v in families.items()
        },
        "exploratory": len(scenarios) < 20,
    }


def paired_compare(baseline, candidate, samples=2000, seed=42):
    def slots(runs):
        result = {}
        for r in runs:
            key = (r["scenario_id"], r["fault"], r["repeat_index"])
            if key in result:
                raise ValueError("Compare one configuration per side")
            result[key] = r
        return result

    a, b = slots(baseline), slots(candidate)
    if set(a) != set(b) or not a:
        raise ValueError("Unmatched paired slots")
    blocks = defaultdict(list)
    for key in a:
        if (
            a[key]["scenario_hash"] != b[key]["scenario_hash"]
            or a[key]["initial_hash"] != b[key]["initial_hash"]
            or a[key].get("policy_hash") != b[key].get("policy_hash")
        ):
            raise ValueError("Mismatched frozen inputs")
        blocks[key[0]].append(int(b[key]["success"]) - int(a[key]["success"]))
    means = [statistics.mean(v) for v in blocks.values()]
    rng = random.Random(seed)
    bootstrap = [
        statistics.mean(rng.choices(means, k=len(means))) for _ in range(samples)
    ]
    return {
        "paired_difference": statistics.mean(means),
        "ci": [percentile(bootstrap, 0.025), percentile(bootstrap, 0.975)],
        "independent_scenarios": len(means),
        "paired_slots": len(a),
        "sampling_unit": "scenario",
        "exploratory": len(means) < 20,
        "baseline": summarize(baseline),
        "candidate": summarize(candidate),
    }
