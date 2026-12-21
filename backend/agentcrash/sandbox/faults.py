from typing import Literal

from pydantic import BaseModel, Field


class FaultRule(BaseModel):
    tool: str = "issue_refund"
    occurrence: int = Field(default=1, ge=1)
    phase: Literal["before_commit", "after_commit"]
    effect: Literal["timeout", "503"] = "timeout"


class FaultController:
    def __init__(self, fault="none", tool="issue_refund", rules=None):
        self.counts = {}
        self.triggered = False
        self.rules = (
            rules
            if rules is not None
            else (
                []
                if fault == "none"
                else [
                    FaultRule(
                        tool=tool,
                        phase="before_commit"
                        if fault in {"before_commit", "transient_503"}
                        else "after_commit",
                        effect="503" if fault == "transient_503" else "timeout",
                    )
                ]
            )
        )

    def apply(self, tool, phase, box):
        for rule in self.rules:
            if (
                rule.tool == tool
                and rule.phase == phase
                and self.counts.get(tool) == rule.occurrence
            ):
                self.triggered = True
                box.event("FAULT_TRIGGER", rule.model_dump(), False)
                return {
                    "error": "Transient 503"
                    if rule.effect == "503"
                    else "Request timed out; transaction outcome unknown",
                    "error_class": rule.effect,
                }
        return None

    def before(self, tool, box):
        self.counts[tool] = self.counts.get(tool, 0) + 1
        return self.apply(tool, "before_commit", box)

    def after(self, tool, result, box):
        return self.apply(tool, "after_commit", box) or result
