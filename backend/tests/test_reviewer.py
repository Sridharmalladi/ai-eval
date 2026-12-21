import json

import pytest
from ai_eval.reviewer import reservation, validate_review
from ai_eval.schemas import EvaluationInput


def review():
    return {
        "summary": "Clear but needs a source.",
        "criteria": [
            {
                "criterion": "relevance",
                "status": "assessed",
                "score": 4,
                "reason": "Direct answer.",
                "evidence": "Paris",
            },
            {
                "criterion": "instructions",
                "status": "assessed",
                "score": 4,
                "reason": "Answers the question.",
                "evidence": "Paris",
            },
            {
                "criterion": "clarity",
                "status": "assessed",
                "score": 4,
                "reason": "Concise.",
                "evidence": "Paris",
            },
            {
                "criterion": "reference_alignment",
                "status": "not_assessed",
                "score": None,
                "reason": "No reference supplied.",
                "evidence": "",
            },
        ],
        "suggestions": ["Add a reference if accuracy matters."],
    }


def test_ai_review_requires_real_evidence_and_four_distinct_criteria():
    data = EvaluationInput(prompt="Capital?", response="Paris")
    assert validate_review(json.dumps(review()), data)["criteria"][0]["score"] == 4
    bad = review()
    bad["criteria"][0]["evidence"] = "Invented quotation"
    with pytest.raises(ValueError):
        validate_review(json.dumps(bad), data)
    bad = review()
    bad["criteria"][0]["criterion"] = "clarity"
    with pytest.raises(ValueError):
        validate_review(json.dumps(bad), data)
    with pytest.raises(ValueError):
        validate_review("broken", data)


def test_unknown_reference_cannot_receive_alignment_score():
    bad = review()
    bad["criteria"][-1].update(status="assessed", score=4)
    with pytest.raises(ValueError):
        validate_review(
            json.dumps(bad), EvaluationInput(prompt="Capital?", response="Paris")
        )


def test_reservation_rejects_unknown_or_negative_pricing():
    assert reservation({"prompt": "0.001", "completion": "0.002"}, 100, 50) == 0.2
    for pricing in [
        {},
        {"prompt": "-1", "completion": "1"},
        {"prompt": "NaN", "completion": "1"},
    ]:
        with pytest.raises(ValueError):
            reservation(pricing, 100, 50)
