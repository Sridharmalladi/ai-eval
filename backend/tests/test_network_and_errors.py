import asyncio
import socket

import httpx
from agentcrash.benchmark.loader import load_benchmark
from agentcrash.experiments.runner import run_case


class BrokenProvider:
    async def next_action(self, context):
        raise httpx.ConnectError("Provider unavailable")


def test_provider_failure_is_not_agent_output():
    result = asyncio.run(run_case(load_benchmark()[0], adapter=BrokenProvider()))
    assert result["status"] == "infra_error"
    assert result["quality"] == "not_evaluable"
    assert not any(e["type"] == "MODEL_RESPONSE" for e in result["events"])


def test_entire_offline_benchmark_needs_no_network(monkeypatch):
    def denied(*args, **kwargs):
        raise AssertionError("Unexpected outbound network")

    monkeypatch.setattr(socket.socket, "connect", denied)
    for case in load_benchmark():
        result = asyncio.run(run_case(case, fault="after_commit"))
        assert result["success"], case.id
