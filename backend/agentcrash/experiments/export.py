import csv
import io
import json
import re

from agentcrash.evaluation.statistics import summarize

SENSITIVE = {"authorization", "api_key", "openrouter_api_key", "session_token"}


def sanitize(value):
    if isinstance(value, dict):
        return {
            k: "[REDACTED]" if k.lower() in SENSITIVE else sanitize(v)
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [sanitize(v) for v in value]
    if isinstance(value, str):
        return re.sub(r"(?:sk-or-v1-|gh[op]_)[A-Za-z0-9_-]+", "[REDACTED]", value)
    return value


def export_experiment(store, ident, fmt="json"):
    experiment = store.get(ident)
    runs = store.list("run", ident)
    if fmt == "csv":
        output = io.StringIO()
        writer = csv.DictWriter(
            output,
            fieldnames=[
                "id",
                "status",
                "scenario_id",
                "config_id",
                "fault",
                "success",
                "latency_ms",
                "cost",
            ],
        )
        writer.writeheader()
        for r in runs:
            writer.writerow(
                {
                    "id": r["id"],
                    "status": r["status"],
                    **{k: r["payload"].get(k) for k in writer.fieldnames[2:]},
                }
            )
        return output.getvalue()
    if fmt != "json":
        raise ValueError("Unsupported format")
    return json.dumps(
        sanitize(
            {
                "export_version": 1,
                "experiment": experiment,
                "runs": runs,
                "metrics": summarize([r["payload"] for r in runs]),
                "limitations": [
                    "Synthetic scripted runs are not live model performance",
                    "Draft benchmark requires human review",
                ],
            }
        ),
        indent=2,
    )
