"""CLI for the same priced, automatic workflow as the browser."""

import argparse
import json
import time
from pathlib import Path

import httpx


def main():
    parser = argparse.ArgumentParser(
        prog="ai-eval",
        description="Generate and cross-evaluate AI answers with the built-in quality rubric.",
    )
    parser.add_argument("--api-url", default="http://127.0.0.1:8000")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("models", help="List available answer and reviewer models")
    commands.add_parser("rubric", help="Show the five built-in quality criteria")
    run = commands.add_parser(
        "evaluate", help="Estimate or run automatic generation and evaluation"
    )
    run.add_argument("--question", default="")
    run.add_argument(
        "--answer", help="Evaluate a pasted answer instead of generating one"
    )
    run.add_argument("--reference", default="")
    run.add_argument("--models", nargs="+", default=[])
    run.add_argument("--judge", required=True)
    run.add_argument("--practice-set", action="store_true")
    run.add_argument("--budget-usd", type=float, default=0.25)
    run.add_argument(
        "--approve",
        action="store_true",
        help="Approve inference up to the specified budget; otherwise only show an estimate",
    )
    run.add_argument("--output", type=Path)
    run.add_argument("--wait-seconds", type=int, default=300)
    args = parser.parse_args()
    try:
        with httpx.Client(base_url=args.api_url, timeout=75) as client:
            if args.command != "evaluate":
                response = client.get(
                    "/api/model-catalog" if args.command == "models" else "/api/rubric"
                )
                response.raise_for_status()
                print(json.dumps(response.json(), indent=2))
                return
            body = {
                "mode": "paste" if args.answer is not None else "generate",
                "prompt": args.question,
                "response": args.answer or "",
                "reference": args.reference,
                "source_models": args.models,
                "judge_model": args.judge,
                "practice_set": args.practice_set,
                "budget_usd": args.budget_usd,
            }
            response = client.post("/api/plans", json=body)
            response.raise_for_status()
            plan = response.json()
            if not args.approve:
                print(json.dumps(plan, indent=2))
                return
            response = client.post(
                "/api/runs", json={"plan_id": plan["id"], "approved": True}
            )
            response.raise_for_status()
            result = response.json()
            deadline = time.monotonic() + max(1, min(3600, args.wait_seconds))
            while (
                result["status"] in {"queued", "running"}
                and time.monotonic() < deadline
            ):
                time.sleep(1)
                response = client.get(f"/api/runs/{result['id']}")
                response.raise_for_status()
                result = response.json()
            text = json.dumps(result, indent=2)
            if args.output:
                args.output.write_text(text + "\n")
            print(text)
            if result["status"] != "completed":
                raise SystemExit(2)
    except httpx.HTTPStatusError as exc:
        parser.exit(
            1, f"API request failed ({exc.response.status_code}): {exc.response.text}\n"
        )
    except (httpx.HTTPError, OSError, ValueError) as exc:
        parser.exit(1, f"Could not complete evaluation: {exc}\n")
