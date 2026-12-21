"""Output quality checks must be explicit and never invent semantic accuracy."""

import pytest
from ai_eval.evaluator import evaluate
from ai_eval.schemas import EvaluationInput


def test_reference_match_is_case_and_whitespace_normalized():
    result = evaluate(
        EvaluationInput(
            prompt="Capital of France?", response=" Paris. ", reference="paris."
        )
    )
    assert (
        next(c for c in result["checks"] if c["id"] == "reference_match")["status"]
        == "pass"
    )


def test_different_wording_is_not_claimed_inaccurate():
    result = evaluate(
        EvaluationInput(
            prompt="Capital?", response="Paris is the capital.", reference="Paris"
        )
    )
    check = next(c for c in result["checks"] if c["id"] == "reference_match")
    assert check["status"] == "review"
    assert "not a factual accuracy verdict" in check["reason"]


def test_unconfigured_checks_are_not_counted_as_passes():
    result = evaluate(
        EvaluationInput(prompt="Explain rain", response="Water falls from clouds.")
    )
    assert result["summary"]["checked"] == 0
    assert result["summary"]["passed"] == 0
    assert result["checks"][-1]["status"] == "not_checked"


def test_requirements_and_forbidden_text_have_evidence():
    result = evaluate(
        EvaluationInput(
            prompt="Summarize",
            response="A short summary. Buy now!",
            required_phrases=["summary", "sources"],
            forbidden_phrases=["buy now"],
        )
    )
    assert result["summary"]["failed"] == 2
    assert any("sources" in c["reason"] for c in result["checks"])
    assert any("buy now" in c["evidence"].lower() for c in result["checks"])


@pytest.mark.parametrize(
    "text,expected",
    [('{"ok":true}', "pass"), ("```json\n{}\n```", "fail"), ('{"value": NaN}', "fail")],
)
def test_json_contract(text, expected):
    result = evaluate(
        EvaluationInput(prompt="Return JSON", response=text, output_format="json")
    )
    assert (
        next(c for c in result["checks"] if c["id"] == "json_format")["status"]
        == expected
    )


def test_word_limit_and_empty_input():
    result = evaluate(
        EvaluationInput(prompt="Keep it short", response="one two three", max_words=2)
    )
    assert any(
        c["id"] == "word_limit" and c["status"] == "fail" for c in result["checks"]
    )
    with pytest.raises(ValueError):
        EvaluationInput(prompt="  ", response="answer")
