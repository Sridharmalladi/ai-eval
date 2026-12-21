import argparse
import asyncio
import json
from pathlib import Path

import yaml

from agentcrash.benchmark.loader import load_benchmark
from agentcrash.config import Settings
from agentcrash.evaluation.release_gate import GatePolicy, evaluate_gate
from agentcrash.evaluation.statistics import paired_compare
from agentcrash.experiments.export import export_experiment
from agentcrash.experiments.replay import replay_run
from agentcrash.jobs.store import Store
from agentcrash.jobs.worker import Manifest, Worker


def read(path):
    return yaml.safe_load(Path(path).read_text())


async def execute(manifest, store):
    worker = Worker(store)
    exp = worker.submit(manifest)
    worker.start()
    while store.get(exp["id"])["status"] in {"queued", "running"}:
        await asyncio.sleep(0.02)
    await worker.close()
    return store.get(exp["id"])


def main():
    parser = argparse.ArgumentParser(prog="agentcrash")
    sub = parser.add_subparsers(dest="command", required=True)
    validate = sub.add_parser("validate-benchmark")
    validate.add_argument("--path", default="benchmark")
    demo = sub.add_parser("demo")
    demo.add_argument("--offline", action="store_true", required=True)
    run = sub.add_parser("run")
    run.add_argument("--manifest", required=True)
    run.add_argument("--offline", action="store_true", required=True)
    replay = sub.add_parser("replay")
    replay.add_argument("--run-id", required=True)
    replay.add_argument("--intervention", default="safe_retry")
    replay.add_argument("--repeats", type=int, default=3)
    for name in ["compare", "gate"]:
        p = sub.add_parser(name)
        p.add_argument("--baseline", required=True)
        p.add_argument("--candidate", required=True)
        p.add_argument("--output")
        if name == "gate":
            p.add_argument("--policy")
    export = sub.add_parser("export")
    export.add_argument("--experiment", required=True)
    export.add_argument("--format", choices=["json", "csv"], default="json")
    args = parser.parse_args()
    code = 0
    try:
        store = Store(Settings().database_url)
        if args.command == "validate-benchmark":
            result = {
                "valid": True,
                "cases": len(load_benchmark(args.path)),
                "review": "draft",
            }
        elif args.command in {"demo", "run"}:
            manifest = (
                Manifest(scenario_ids=["retail.standard.001"])
                if args.command == "demo"
                else Manifest.model_validate(read(args.manifest))
            )
            result = asyncio.run(execute(manifest, store))
        elif args.command == "replay":
            result = asyncio.run(
                replay_run(
                    store.get(args.run_id)["payload"], args.intervention, args.repeats
                )
            )
            result = store.create("replay", result, parent_id=args.run_id)
        elif args.command == "export":
            print(export_experiment(store, args.experiment, args.format))
            return
        else:
            baseline = [r["payload"] for r in store.list("run", args.baseline)]
            candidate = [r["payload"] for r in store.list("run", args.candidate)]
            # One config per comparison; choose baseline naive / candidate safe when a mixed demo is supplied.
            if (
                len({r["config_id"] for r in baseline}) > 1
                or len({r["config_id"] for r in candidate}) > 1
            ):
                raise ValueError(
                    "Each comparison experiment must contain exactly one configuration; use separate baseline/candidate manifests"
                )
            result = (
                paired_compare(baseline, candidate)
                if args.command == "compare"
                else evaluate_gate(
                    baseline,
                    candidate,
                    GatePolicy.model_validate(read(args.policy))
                    if args.policy
                    else None,
                )
            )
            code = result.get("exit_code", 0)
            if args.output:
                Path(args.output).write_text(json.dumps(result, indent=2))
        print(json.dumps(result, indent=2))
    except (ValueError, KeyError, OSError) as exc:
        print(json.dumps({"error": str(exc)}))
        code = 3
    raise SystemExit(code)
