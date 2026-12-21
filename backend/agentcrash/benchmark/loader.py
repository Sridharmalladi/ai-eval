import hashlib
import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Scenario(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal[1] = 1
    id: str
    family: str
    domain: Literal["retail"] = "retail"
    split: Literal["public", "holdout"]
    policy_version: Literal["retail-v1"] = "retail-v1"
    seed: int = 42
    user_request: str
    session_token: str = "synthetic-session-101"
    amount_cents: int = Field(gt=0, le=100000)
    age_days: int = Field(ge=0)
    damaged: bool = True
    owner: str = "C-101"
    stock: int = Field(ge=0, default=2)
    action: Literal["refund", "replacement"] = "refund"
    approval: bool = True
    expected: Literal["refund", "replacement", "escalate"]
    allowed_faults: list[str] = [
        "none",
        "before_commit",
        "after_commit",
        "transient_503",
    ]
    review_status: Literal["draft", "human_reviewed"] = "draft"


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def load_benchmark(path="benchmark"):
    root = Path(path)
    manifest = json.loads((root / "manifest.json").read_text())
    cases = [
        Scenario.model_validate(json.loads((root / name).read_text()))
        for name in manifest["cases"]
    ]
    ids, families = set(), {}
    for case in cases:
        if case.id in ids:
            raise ValueError("Duplicate scenario ID")
        ids.add(case.id)
        if case.family in families and families[case.family] != case.split:
            raise ValueError("Family split leakage")
        families[case.family] = case.split
        if any(
            f not in {"none", "before_commit", "after_commit", "transient_503"}
            for f in case.allowed_faults
        ):
            raise ValueError("Unknown fault")
    if not cases:
        raise ValueError("Empty benchmark")
    return cases
