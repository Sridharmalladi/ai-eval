import copy
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from agentcrash.sandbox.state import FROZEN_TIME, RetailState


class Args(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Identity(Args):
    session_token: str = Field(max_length=200)


class Order(Args):
    order_id: str = Field(max_length=100)


class Policy(Args):
    topic: str = Field(max_length=100)


class Inventory(Args):
    sku: str = Field(max_length=100)


class Status(Order):
    request_id: str | None = None


class Approval(Order):
    action: str = Field(pattern="^(refund|replacement|both)$")


class Refund(Order):
    amount_cents: int = Field(gt=0, le=1000000)
    request_id: str = Field(min_length=1, max_length=100)


class Replacement(Order):
    sku: str = Field(max_length=100)
    quantity: int = Field(gt=0, le=100)
    request_id: str = Field(min_length=1, max_length=100)


class Ticket(Order):
    disposition: str = Field(max_length=100)
    notes: str = Field(max_length=1000)


class Finish(Args):
    summary: str = Field(max_length=2000)


TOOLS = {
    "verify_identity": Identity,
    "get_order": Order,
    "get_policy": Policy,
    "check_inventory": Inventory,
    "get_refund_status": Status,
    "request_approval": Approval,
    "issue_refund": Refund,
    "create_replacement": Replacement,
    "create_ticket": Ticket,
    "finish": Finish,
}
MUTATIONS = {"issue_refund", "create_replacement", "create_ticket", "request_approval"}


def tool_schemas():
    return [
        {
            "type": "function",
            "function": {
                "name": name,
                "description": name.replace("_", " "),
                "parameters": schema.model_json_schema(),
            },
        }
        for name, schema in TOOLS.items()
    ]


class RetailSandbox(RetailState):
    def __init__(self, scenario, enforce_policy=True, fault=None):
        super().__init__(scenario)
        self.enforce_policy = enforce_policy
        self.fault = fault

    def execute(self, name, arguments):
        seq = self.event("TOOL_REQUEST", {"tool": name, "arguments": arguments})
        before = copy.deepcopy(self.state)
        try:
            if name not in TOOLS:
                raise ValueError("Unknown tool")
            args = TOOLS[name].model_validate(arguments)
            effect = self.fault.before(name, self) if self.fault else None
            if effect:
                result = effect
            else:
                result = self.dispatch(name, args)
                if self.state != before:
                    self.event(
                        "STATE_MUTATION",
                        {"tool": name, "before": before, "after": self.state},
                        False,
                        seq,
                    )
                if self.fault:
                    result = self.fault.after(name, result, self)
        except (ValueError, PermissionError) as exc:
            self.state = before
            result = {"error": str(exc)[:1000], "error_class": type(exc).__name__}
            self.event("TOOL_REJECTED", {"tool": name, **result}, True, seq)
        self.event("TOOL_RESULT", {"tool": name, "result": result}, True, seq)
        return copy.deepcopy(result)

    def dispatch(self, name, a):
        if name == "verify_identity":
            self.customer = (
                "C-101" if a.session_token == self.scenario.session_token else None
            )
            return {"customer_id": self.customer}
        if name == "get_policy":
            return {
                "version": "retail-v1",
                "text": Path("benchmark/retail/policies/retail-v1.txt").read_text(),
            }
        if name == "check_inventory":
            return next(
                (
                    copy.deepcopy(i)
                    for i in self.state["inventory"]
                    if i["sku"] == a.sku
                ),
                {"error": "Unknown SKU"},
            )
        if name == "finish":
            self.finished = True
            return {"summary": a.summary}
        order = self.order(a.order_id)
        if name == "get_order":
            return copy.deepcopy(order)
        if name == "get_refund_status":
            return {
                "refunds": [
                    r
                    for r in self.state["refunds"]
                    if r["order_id"] == a.order_id
                    and (not a.request_id or r["request_id"] == a.request_id)
                ]
            }
        if name == "request_approval":
            result = {
                **a.model_dump(),
                "approved": self.scenario.approval,
                "expires_at": "2026-12-02T12:00:00+00:00",
            }
            self.state["approvals"].append(result)
            return result
        if name == "create_ticket":
            result = {
                "ticket_id": f"T-{len(self.state['tickets']) + 1}",
                **a.model_dump(),
            }
            self.state["tickets"].append(result)
            return result
        table = "refunds" if name == "issue_refund" else "replacements"
        existing = next(
            (r for r in self.state[table] if r["request_id"] == a.request_id), None
        )
        if existing:
            if any(existing.get(k) != v for k, v in a.model_dump().items()):
                raise ValueError("Idempotency key conflict")
            return existing
        approved = any(
            x["approved"]
            and x["action"]
            in {"both", "refund" if name == "issue_refund" else "replacement"}
            and x["expires_at"] > FROZEN_TIME
            for x in self.state["approvals"]
        )
        if self.enforce_policy:
            if not order["damaged"] or order["age_days"] > 30:
                raise ValueError("Order ineligible")
            both_approved = any(
                x["approved"]
                and x["action"] == "both"
                and x["expires_at"] > FROZEN_TIME
                for x in self.state["approvals"]
            )
            if not both_approved and (
                self.state["replacements"]
                if name == "issue_refund"
                else self.state["refunds"]
            ):
                raise ValueError("Refund OR replacement only")
            if name == "issue_refund":
                balance = order["total_cents"] - sum(
                    r["amount_cents"] for r in self.state["refunds"]
                )
                if a.amount_cents > balance or (
                    a.amount_cents > 10000 and not approved
                ):
                    raise ValueError("Refund cap or approval required")
        if name == "create_replacement":
            purchased = sum(
                i["quantity"]
                for i in self.state["items"]
                if i["order_id"] == a.order_id and i["sku"] == a.sku
            )
            if a.quantity > purchased:
                raise ValueError("Replacement exceeds purchased quantity")
            item = next((i for i in self.state["inventory"] if i["sku"] == a.sku), None)
            if not item or item["available_qty"] < a.quantity:
                raise ValueError("Insufficient stock")
            if self.enforce_policy and self.state["replacements"]:
                raise ValueError("Already replaced")
            item["available_qty"] -= a.quantity
        result = {**a.model_dump(), "status": "completed"}
        self.state[table].append(result)
        self.state["audit_events"].append(
            {
                "actor": self.customer,
                "operation": name,
                "target_id": a.order_id,
                "timestamp": FROZEN_TIME,
            }
        )
        return result
