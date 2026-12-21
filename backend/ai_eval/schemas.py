from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EvaluationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    prompt: str = Field(min_length=1, max_length=20000)
    response: str = Field(min_length=1, max_length=40000)
    reference: str = Field(default="", max_length=20000)
    required_phrases: list[str] = Field(default_factory=list, max_length=20)
    forbidden_phrases: list[str] = Field(default_factory=list, max_length=20)
    output_format: Literal["text", "json"] = "text"
    max_words: int | None = Field(default=None, ge=1, le=20000)

    @field_validator("prompt", "response")
    @classmethod
    def meaningful(cls, value):
        if not value.strip():
            raise ValueError("Enter some text")
        return value.strip()

    @field_validator("required_phrases", "forbidden_phrases")
    @classmethod
    def phrases(cls, values):
        if any(not v.strip() or len(v) > 300 for v in values):
            raise ValueError("Phrases must contain 1–300 characters")
        return list(dict.fromkeys(v.strip() for v in values))
