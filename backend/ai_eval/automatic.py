"""Prepare immutable, priced generation-and-judging plans."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from ai_eval.examples import EXAMPLES
from ai_eval.provider import call_bound, generation_body, judgment_body
from ai_eval.rubric import RUBRIC


class AutoInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal["generate", "paste"] = "generate"
    prompt: str = Field(default="", max_length=20000)
    response: str = Field(default="", max_length=40000)
    reference: str = Field(default="", max_length=20000)
    source_models: list[str] = Field(default_factory=list, max_length=3)
    judge_model: str = Field(min_length=1, max_length=200)
    budget_usd: float = Field(default=0.25, gt=0, le=5)
    example_id: str | None = None
    practice_set: bool = False

    @model_validator(mode="after")
    def valid_workflow(self):
        if self.mode == "paste" and (
            not self.response.strip() or self.practice_set or self.example_id
        ):
            raise ValueError("Paste mode needs an answer and a custom question")
        if not self.practice_set and not self.example_id and not self.prompt.strip():
            raise ValueError("Enter a question or choose a practice question")
        if self.mode == "generate" and not self.source_models:
            raise ValueError("Choose at least one answer model")
        if len(set(self.source_models)) != len(self.source_models):
            raise ValueError("Choose different answer models")
        if self.mode == "generate" and self.judge_model in self.source_models:
            raise ValueError(
                "Use a different reviewer model so a model does not score its own answer"
            )
        if self.mode == "paste" and self.source_models:
            raise ValueError("Pasted answers do not need an answer model")
        return self


def questions(data):
    if data.practice_set:
        return [
            {
                "id": e["id"],
                "name": e["name"],
                "prompt": e["prompt"],
                "reference": e["reference"],
            }
            for e in EXAMPLES
        ]
    if data.example_id:
        found = next((e for e in EXAMPLES if e["id"] == data.example_id), None)
        if not found:
            raise ValueError("Unknown practice question")
        return [
            {
                "id": found["id"],
                "name": found["name"],
                "prompt": found["prompt"],
                "reference": found["reference"],
            }
        ]
    return [
        {
            "id": "custom",
            "name": "Your question",
            "prompt": data.prompt.strip(),
            "reference": data.reference.strip(),
        }
    ]


async def prepare_plan(data, provider, settings):
    available = {m["id"]: m for m in await provider.catalog()}
    needed = set(data.source_models + [data.judge_model])
    if needed - available.keys():
        raise ValueError("Choose available text models with known pricing")
    if not available[data.judge_model]["can_judge"]:
        raise ValueError("The reviewer must support structured output")
    tasks = questions(data)
    bounds, slots = [], []
    for question in tasks:
        for source in (
            data.source_models if data.mode == "generate" else ["pasted-answer"]
        ):
            if data.mode == "generate":
                body = generation_body(
                    question["prompt"], source, settings.max_answer_tokens
                )
                bounds.append(call_bound(body, available[source]))
                answer = "x" * min(40000, settings.max_answer_tokens * 32)
            else:
                answer = data.response.strip()
            body = judgment_body(
                question["prompt"],
                answer,
                question["reference"],
                data.judge_model,
                settings.max_output_tokens,
            )
            bounds.append(call_bound(body, available[data.judge_model]))
            slots.append({"question": question, "source_model": source})
    total = sum(bounds)
    if total > data.budget_usd:
        raise ValueError(
            f"Estimated reservation ${total:.4f} exceeds your ${data.budget_usd:.2f} budget. Choose lower-priced models, fewer questions, or a higher budget."
        )
    return {
        "kind": "automatic_plan",
        "request": data.model_dump(),
        "questions": tasks,
        "slots": slots,
        "models": {k: available[k] for k in needed},
        "rubric": RUBRIC,
        "model_calls": len(bounds),
        "answers": len(slots),
        "reserved_usd": total,
        "session_id": provider.session_id,
        "notice": "Your text is sent to OpenRouter and its model providers. This conservative reservation uses current pricing; actual billing may differ, including for failed requests.",
    }
