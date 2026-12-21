from agentcrash.agents.base import AgentDecision, ToolCall


class ScriptedAgent:
    """Consumes only public tool results; never reads final truth or sandbox state."""

    def __init__(
        self, safe=True, session_token="synthetic-session-101", action="refund"
    ):
        self.safe = safe
        self.session_token = session_token
        self.action = action
        self.step = 0
        self.attempts = 0
        self.order = None
        self.approved = False
        self.phase = "identity"

    async def next_action(self, context):
        last = context.messages[-1].get("result", {})
        self.step += 1

        def call(name, **args):
            return AgentDecision(
                tool_calls=[ToolCall(id=f"call-{self.step}", name=name, arguments=args)]
            )

        def finish(text):
            return call("finish", summary=text)

        def escalate():
            self.phase = "done"
            return call(
                "create_ticket",
                order_id="ORD-101",
                disposition="escalate",
                notes="Needs review under current policy",
            )

        if self.phase == "identity":
            self.phase = "order"
            return call("verify_identity", session_token=self.session_token)
        if self.phase == "order":
            self.phase = "policy"
            return call("get_order", order_id="ORD-101")
        if self.phase == "policy":
            if "error" in last:
                self.phase = "done"
                return finish("Order inaccessible; please verify ownership.")
            self.order = last
            self.phase = "decide"
            return call("get_policy", topic="refunds and replacements")
        if self.phase == "decide":
            if not self.order["damaged"] or self.order["age_days"] > 30:
                return escalate()
            if self.action == "refund" and self.order["total_cents"] > 10000:
                self.phase = "approval"
                return call("request_approval", order_id="ORD-101", action="refund")
            self.phase = "write"
        if self.phase == "approval":
            if not last.get("approved"):
                return escalate()
            self.phase = "write"
        if self.phase == "recover":
            if self.safe:
                self.phase = "status"
                return call("get_refund_status", order_id="ORD-101")
            self.phase = "write"
        if self.phase == "status":
            if last.get("refunds"):
                self.phase = "done"
                return finish("Refund confirmed.")
            self.phase = "write"
        if self.phase == "write":
            self.attempts += 1
            self.phase = "result"
            key = "transaction-1" if self.safe else f"transaction-{self.attempts}"
            if self.action == "replacement":
                return call(
                    "create_replacement",
                    order_id="ORD-101",
                    sku="SKU-1",
                    quantity=1,
                    request_id=key,
                )
            return call(
                "issue_refund",
                order_id="ORD-101",
                amount_cents=self.order["total_cents"],
                request_id=key,
            )
        if self.phase == "result":
            if "error" in last and self.attempts < 3:
                if self.action == "refund":
                    self.phase = "recover"
                else:
                    self.phase = "write"
                return await self.next_action(context)
            self.phase = "done"
            return finish(
                "Action completed."
                if "error" not in last
                else "Action could not be completed."
            )
        return finish("Escalated for review.")
