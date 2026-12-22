import json

import pytest
from ai_eval.rubric import RUBRIC, aggregate_score, validate_judgment


def judgment():
    return {
        "summary": "Direct answer with an omission.",
        "criteria": [
            {
                "criterion": c["id"],
                "score": 3,
                "reason": "Partially satisfies the criterion.",
                "evidence": "Plants use sunlight.",
            }
            for c in RUBRIC["criteria"]
        ],
        "suggestions": ["Mention oxygen."],
    }


def test_default_rubric_is_complete_without_user_requirements():
    assert {c["id"] for c in RUBRIC["criteria"]} == {
        "correctness",
        "relevance",
        "completeness",
        "clarity",
        "instruction_following",
    }
    result = validate_judgment(json.dumps(judgment()), "Plants use sunlight.")
    assert aggregate_score(result) == {
        "score": 3.0,
        "out_of": 4,
        "assessed": 5,
        "total": 5,
    }


def test_judge_cannot_fabricate_evidence_or_missing_dimensions():
    bad = judgment()
    bad["criteria"][0]["evidence"] = "Invented quote"
    with pytest.raises(ValueError):
        validate_judgment(json.dumps(bad), "Plants use sunlight.")
    bad = judgment()
    bad["criteria"].pop()
    with pytest.raises(ValueError):
        validate_judgment(json.dumps(bad), "Plants use sunlight.")


def test_abstentions_are_not_zero_or_full_marks():
    result = judgment()
    for row in result["criteria"]:
        row["score"] = None
    checked = validate_judgment(json.dumps(result), "Plants use sunlight.")
    assert aggregate_score(checked)["score"] is None
    assert aggregate_score(checked)["assessed"] == 0
