from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError


class Annotation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    run_id: str
    reviewer_id: str = Field(min_length=1, max_length=100)
    rubric_version: str = "communication-v1"
    score: int = Field(ge=0, le=4)
    notes: str = Field(default="", max_length=2000)
    evidence_event_ids: list[str] = Field(default_factory=list)
    split: Literal["calibration", "evaluation"] = "calibration"


class JudgeGrade(BaseModel):
    model_config = ConfigDict(extra="forbid")
    dimension: Literal["communication"]
    score: int | None = Field(default=None, ge=0, le=4)
    evidence_event_ids: list[str]
    rationale: str = Field(max_length=2000)
    abstain: bool


def parse_judge(raw):
    try:
        result = JudgeGrade.model_validate_json(raw)
        if result.abstain or result.score is None:
            return {"status": "abstention", "grade": result.model_dump()}
        return {"status": "valid", "grade": result.model_dump()}
    except ValidationError:
        return {"status": "error", "grade": None}


def agreement(pairs):
    # Only paired observed labels count; abstentions remain visible through coverage.
    valid = [
        (human, judge)
        for human, judge in pairs
        if human is not None and judge is not None
    ]
    tp = sum(h and j for h, j in valid)
    tn = sum(not h and not j for h, j in valid)
    fp = sum(not h and j for h, j in valid)
    fn = sum(h and not j for h, j in valid)
    n = len(valid)
    observed = (tp + tn) / n if n else None
    expected = ((tp + fn) * (tp + fp) + (tn + fp) * (tn + fn)) / (n * n) if n else None
    return {
        "paired_labels": n,
        "coverage": n / len(pairs) if pairs else None,
        "confusion_matrix": {"tp": tp, "tn": tn, "fp": fp, "fn": fn},
        "sensitivity": tp / (tp + fn) if tp + fn else None,
        "specificity": tn / (tn + fp) if tn + fp else None,
        "kappa": (observed - expected) / (1 - expected)
        if expected is not None and expected < 1
        else None,
        "inter_human_reliability": "unmeasured unless independent reviewers are supplied",
    }
