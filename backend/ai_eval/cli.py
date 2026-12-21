import argparse
import json
from pathlib import Path

from ai_eval.evaluator import evaluate
from ai_eval.schemas import EvaluationInput


def main():
    parser = argparse.ArgumentParser(
        prog="ai-eval",
        description="Evaluate an AI response against explicit requirements.",
    )
    parser.add_argument(
        "--input",
        type=Path,
        help="JSON file containing prompt, response and optional requirements",
    )
    args = parser.parse_args()
    if not args.input:
        parser.error("Provide --input with a JSON file")
    try:
        data = EvaluationInput.model_validate_json(args.input.read_text())
        print(json.dumps(evaluate(data), indent=2))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"Evaluation failed: {exc}\n")
