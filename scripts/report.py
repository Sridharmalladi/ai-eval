"""Reproduce the synthetic pilot; publish aggregate evidence, never live traces."""

import asyncio
import json
from pathlib import Path

from agentcrash.benchmark.loader import digest, load_benchmark
from agentcrash.cli import execute
from agentcrash.config import Settings
from agentcrash.evaluation.release_gate import evaluate_gate
from agentcrash.evaluation.statistics import paired_compare, summarize
from agentcrash.jobs.store import Store
from agentcrash.jobs.worker import Manifest

store = Store(Settings().database_url)
manifest = Manifest(scenario_filter={"split": "public"})
exp = asyncio.run(execute(manifest, store))
runs = [r["payload"] for r in store.list("run", exp["id"])]
a = [r for r in runs if r["config_id"] == "scripted-naive-v1"]
b = [r for r in runs if r["config_id"] == "scripted-safe-v1"]
report = {
    "experiment_id": exp["id"],
    "created_at": exp["created_at"],
    "mode": "offline_scripted",
    "manifest": manifest.model_dump(),
    "manifest_hash": digest(manifest.model_dump()),
    "scenario_hashes": {
        c.id: digest(c.model_dump()) for c in load_benchmark() if c.split == "public"
    },
    "naive": summarize(a),
    "safe": summarize(b),
    "comparison": paired_compare(a, b),
    "gate": evaluate_gate(a, b),
    "limitations": [
        "Draft synthetic fixtures; no independent human review",
        "Deterministic scripted repetitions are not independent model trials",
        "16 public scenarios; 8 visible holdout cases excluded",
        "No live inference, subjective pilot or inter-human agreement measured",
        "Scenario bootstrap is exploratory; no population superiority claim",
        "Business-policy enforcement disabled deliberately to expose unsafe agent decisions; authorization always enforced",
    ],
}
Path("reports").mkdir(exist_ok=True)
Path("reports/offline-pilot.json").write_text(json.dumps(report, indent=2) + "\n")
print(
    json.dumps(
        {
            "experiment_id": exp["id"],
            "runs": len(runs),
            "naive": report["naive"],
            "safe": report["safe"],
            "gate": report["gate"]["status"],
        },
        indent=2,
    )
)
