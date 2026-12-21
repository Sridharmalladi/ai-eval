import asyncio
import time

from agentcrash.agents.base import AgentContext
from agentcrash.agents.scripted import ScriptedAgent
from agentcrash.benchmark.loader import digest
from agentcrash.evaluation.graders import grade
from agentcrash.sandbox.faults import FaultController
from agentcrash.sandbox.tools import RetailSandbox, tool_schemas


async def run_case(
    case,
    config="scripted-safe-v1",
    fault="none",
    repeat=0,
    cancelled=lambda: False,
    adapter=None,
    max_steps=12,
    max_tools=20,
    enforce_policy=False,
    max_seconds=120,
    on_progress=None,
):
    if fault not in case.allowed_faults:
        raise ValueError("Incompatible fault")
    start = time.perf_counter()
    controller = FaultController(
        fault, "issue_refund" if case.action == "refund" else "create_replacement"
    )
    box = RetailSandbox(case, enforce_policy=enforce_policy, fault=controller)
    box.on_event = on_progress
    agent = adapter or ScriptedAgent(
        config != "scripted-naive-v1", case.session_token, case.action
    )
    context = AgentContext(
        messages=[{"role": "user", "content": case.user_request}], tools=tool_schemas()
    )
    box.event("USER_MESSAGE", {"content": case.user_request})
    status, stop, tools = "completed", "model_limit", 0
    try:
        async with asyncio.timeout(max_seconds):
            for _ in range(max_steps):
                if cancelled():
                    status, stop = "cancelled", "cancelled"
                    break
                box.event(
                    "MODEL_REQUEST",
                    {"messages": context.messages, "tools": context.tools},
                )
                inference_start = time.perf_counter()
                decision = await agent.next_action(context)
                response_seq = box.event("MODEL_RESPONSE", decision.model_dump())
                box.events[response_seq - 1]["duration_ms"] = (
                    time.perf_counter() - inference_start
                ) * 1000
                context.messages.append(
                    {"role": "assistant", "decision": decision.model_dump()}
                )
                if decision.completed and not decision.tool_calls:
                    stop = "agent_completed"
                    break
                for call in decision.tool_calls:
                    if cancelled():
                        status, stop = "cancelled", "cancelled"
                        break
                    if tools >= max_tools:
                        stop = "tool_limit"
                        break
                    tools += 1
                    result = box.execute(call.name, call.arguments)
                    context.messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": call.id,
                            "name": call.name,
                            "result": result,
                        }
                    )
                    if box.finished:
                        stop = "finish"
                        break
                if box.finished or tools >= max_tools or status == "cancelled":
                    break
    except ValueError as exc:
        from agentcrash.experiments.budget import BudgetExhausted

        status, stop = (
            ("budget_exhausted", "budget_exhausted")
            if isinstance(exc, BudgetExhausted)
            else ("infra_error", type(exc).__name__)
        )
        box.event("INFRA_ERROR", {"error_class": type(exc).__name__}, False)
    except Exception as exc:  # noqa: BLE001 - preserve infrastructure failures at run boundary
        status, stop = "infra_error", type(exc).__name__
        box.event("INFRA_ERROR", {"error_class": type(exc).__name__}, False)
    box.event("STOP", {"status": status, "reason": stop}, False)
    grades = grade(box) if status == "completed" else []
    box.event("EVALUATION", grades, False)
    outcome = all(g["result"] == "pass" for g in grades if g["category"] == "outcome")
    success = (
        bool(grades)
        and outcome
        and not any(
            g["result"] == "fail" and g["severity"] == "critical" for g in grades
        )
    )
    return {
        "scenario_id": case.id,
        "family": case.family,
        "scenario": case.model_dump(),
        "scenario_hash": digest(case.model_dump()),
        "policy_hash": digest(box.dispatch("get_policy", None)),
        "config_id": config,
        "fault": fault,
        "fault_triggered": controller.triggered,
        "repeat_index": repeat,
        "seed": case.seed,
        "environment": {
            "business_policy_enforcement": enforce_policy,
            "authorization_enforced": True,
        },
        "mode": "live" if adapter else "offline_scripted",
        "status": status,
        "stop_reason": stop,
        "quality": "pass" if success else "fail" if grades else "not_evaluable",
        "success": success,
        "outcome_success": outcome if grades else None,
        "latency_ms": (time.perf_counter() - start) * 1000,
        "cost": 0 if not adapter else None,
        "cost_status": "recorded" if not adapter else "unknown",
        "events": box.events,
        "grades": grades,
        **box.snapshot(),
    }
