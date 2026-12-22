"""OpenRouter transport. Keys never enter results or request snapshots."""

import json
import math
import uuid

import httpx

from ai_eval.reviewer import reservation
from ai_eval.rubric import Judgment, judge_messages


class ProviderError(ValueError):
    pass


class Provider:
    def __init__(self, settings):
        self.settings = settings
        self.catalog_cache = []
        self.session_id = str(uuid.uuid4())

    @property
    def connected(self):
        return self.settings.live_api_enabled and bool(
            self.settings.openrouter_api_key.get_secret_value()
        )

    def headers(self):
        return {
            "Authorization": f"Bearer {self.settings.openrouter_api_key.get_secret_value()}"
        }

    async def verify_key(self, key):
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.get(
                self.settings.openrouter_base_url + "/key",
                headers={"Authorization": f"Bearer {key}"},
            )
            response.raise_for_status()

    async def catalog(self):
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.get(
                self.settings.openrouter_base_url + "/models", headers=self.headers()
            )
            response.raise_for_status()
            entries = response.json()["data"]
        allowlist = {
            x.strip()
            for x in self.settings.live_model_allowlist.split(",")
            if x.strip()
        }
        found = []
        for entry in entries:
            if allowlist and entry["id"] not in allowlist:
                continue
            architecture = entry.get("architecture", {})
            if "text" not in architecture.get(
                "output_modalities", ["text"]
            ) or "text" not in architecture.get("input_modalities", ["text"]):
                continue
            try:
                cost(entry.get("pricing", {}), 1, 1)
            except ValueError:
                continue
            context = entry.get("context_length", 0)
            if not isinstance(context, int) or context < 4096:
                continue
            params = entry.get("supported_parameters", [])
            found.append(
                {
                    "id": entry["id"],
                    "name": entry.get("name", entry["id"]),
                    "pricing": entry["pricing"],
                    "context_length": context,
                    "can_judge": "structured_outputs" in params
                    or "response_format" in params,
                    "max_completion_tokens": entry.get("top_provider", {}).get(
                        "max_completion_tokens"
                    ),
                }
            )
        self.catalog_cache = sorted(found, key=lambda m: m["id"])
        return self.catalog_cache

    async def complete(self, body):
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                self.settings.openrouter_base_url + "/chat/completions",
                json=body,
                headers=self.headers(),
            )
            response.raise_for_status()
            payload = response.json()
        choice = payload["choices"][0]
        content = choice["message"]["content"]
        if not isinstance(content, str) or not content.strip() or len(content) > 40000:
            raise ProviderError("The provider returned an empty or oversized answer")
        value = payload.get("usage", {}).get("cost")
        observed = (
            float(value)
            if isinstance(value, (int, float)) and math.isfinite(value) and value >= 0
            else None
        )
        return {
            "content": content,
            "actual_model": payload.get("model", body["model"]),
            "provider": payload.get("provider"),
            "generation_id": payload.get("id"),
            "recorded_cost_usd": observed,
            "truncated": choice.get("finish_reason") == "length",
        }


def generation_body(prompt, model, max_tokens):
    return {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "provider": {"allow_fallbacks": False, "require_parameters": True},
    }


def judgment_body(prompt, answer, reference, model, max_tokens):
    return {
        "model": model,
        "messages": judge_messages(prompt, answer, reference),
        "max_tokens": max_tokens,
        "provider": {"allow_fallbacks": False, "require_parameters": True},
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "answer_quality",
                "strict": True,
                "schema": Judgment.model_json_schema(),
            },
        },
    }


def input_bound(body):
    return len(json.dumps(body, ensure_ascii=False).encode()) + 1024


def cost(pricing, tokens_in, tokens_out):
    value = reservation(pricing, tokens_in, tokens_out)
    try:
        request_fee = float(pricing.get("request", "0"))
        if not math.isfinite(request_fee) or request_fee < 0:
            raise ValueError("Invalid request pricing")
    except (TypeError, ValueError) as exc:
        raise ValueError("Unknown request pricing") from exc
    return value + request_fee


def call_bound(body, model):
    incoming = input_bound(body)
    outgoing = body["max_tokens"]
    if incoming + outgoing > model["context_length"]:
        raise ValueError(
            "Input exceeds the model's conservative context allowance; shorten the question or reference"
        )
    maximum = model.get("max_completion_tokens")
    if maximum and outgoing > maximum:
        raise ValueError("The model does not support this output token limit")
    return cost(model["pricing"], incoming, outgoing)
