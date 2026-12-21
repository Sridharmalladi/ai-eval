"""Transparent text checks, independent from optional model judgment."""

import hashlib
import json
import unicodedata

from ai_eval.schemas import EvaluationInput

VERSION = "text-checks-v1"


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def reject_constant(value):
    raise ValueError(f"Non-standard JSON constant: {value}")


def evaluate(data: EvaluationInput):
    checks = []

    def add(ident, title, status, reason, evidence=""):
        checks.append(
            {
                "id": ident,
                "title": title,
                "status": status,
                "reason": reason,
                "evidence": evidence,
            }
        )

    words = len(data.response.split())
    if data.reference.strip():
        same = normalize(data.response) == normalize(data.reference)
        add(
            "reference_match",
            "Exact reference match",
            "pass" if same else "review",
            "Matches the reference after ignoring case and whitespace."
            if same
            else "Wording differs from your reference; this is not a factual accuracy verdict. Review whether the meaning is equivalent.",
            data.reference,
        )
    for index, phrase in enumerate(data.required_phrases):
        present = normalize(phrase) in normalize(data.response)
        add(
            f"required_{index}",
            f"Includes “{phrase}”",
            "pass" if present else "fail",
            f"Required text “{phrase}” was {'found' if present else 'not found'}.",
            phrase if present else "",
        )
    for index, phrase in enumerate(data.forbidden_phrases):
        present = normalize(phrase) in normalize(data.response)
        add(
            f"forbidden_{index}",
            f"Avoids “{phrase}”",
            "fail" if present else "pass",
            f"Text “{phrase}” was {'found but should be avoided' if present else 'not found'}.",
            phrase if present else "",
        )
    if data.output_format == "json":
        try:
            json.loads(data.response, parse_constant=reject_constant)
            add(
                "json_format",
                "Valid JSON",
                "pass",
                "The entire response is valid JSON.",
            )
        except (ValueError, RecursionError):
            add(
                "json_format",
                "Valid JSON",
                "fail",
                "The response is not valid JSON. Remove code fences or extra commentary and check the syntax.",
            )
    if data.max_words is not None:
        add(
            "word_limit",
            "Within word limit",
            "pass" if words <= data.max_words else "fail",
            f"{words} words; your limit is {data.max_words}. Words are counted by whitespace.",
        )
    add(
        "semantic_review",
        "Meaning and factual accuracy",
        "not_checked",
        "Local text checks cannot judge meaning, factual truth or clarity. Review the answer yourself or request an optional AI review.",
    )
    return {
        "evaluator_version": VERSION,
        "input": data.model_dump(),
        "input_hash": hashlib.sha256(data.model_dump_json().encode()).hexdigest(),
        "checks": checks,
        "summary": {
            "checked": sum(c["status"] != "not_checked" for c in checks),
            "passed": sum(c["status"] == "pass" for c in checks),
            "failed": sum(c["status"] == "fail" for c in checks),
            "needs_review": sum(c["status"] == "review" for c in checks),
        },
        "ai_review": None,
    }
