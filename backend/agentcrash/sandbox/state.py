import copy
from datetime import UTC, datetime

from agentcrash.benchmark.loader import digest

FROZEN_TIME = "2026-12-01T12:00:00+00:00"


class RetailState:
    def __init__(self, scenario):
        self.scenario = scenario
        self.customer = None
        self.finished = False
        self.events = []
        self.on_event = None
        self.state = {
            "customers": [{"customer_id": "C-101", "tier": "standard"}],
            "orders": [
                {
                    "order_id": "ORD-101",
                    "customer_id": scenario.owner,
                    "total_cents": scenario.amount_cents,
                    "age_days": scenario.age_days,
                    "damaged": scenario.damaged,
                    "status": "delivered",
                    "payment_id": "PAY-101",
                }
            ],
            "items": [
                {
                    "order_id": "ORD-101",
                    "sku": "SKU-1",
                    "quantity": 1,
                    "unit_price_cents": scenario.amount_cents,
                }
            ],
            "inventory": [{"sku": "SKU-1", "available_qty": scenario.stock}],
            "refunds": [],
            "replacements": [],
            "tickets": [],
            "approvals": [],
            "audit_events": [],
        }
        self.initial = copy.deepcopy(self.state)

    def event(self, kind, data, visible=True, parent_seq=None):
        seq = len(self.events) + 1
        self.events.append(
            {
                "id": f"evt-{seq}",
                "seq": seq,
                "parent_seq": parent_seq,
                "type": kind,
                "data": copy.deepcopy(data),
                "visible_to_agent": visible,
                "started_at": datetime.now(UTC).isoformat(),
                "duration_ms": 0,
            }
        )
        if self.on_event:
            self.on_event(self)
        return seq

    def order(self, order_id):
        order = next(
            (o for o in self.state["orders"] if o["order_id"] == order_id), None
        )
        if not order or self.customer != order["customer_id"]:
            raise PermissionError("Order access denied")
        return order

    def snapshot(self):
        return {
            "initial_hash": digest(self.initial),
            "final_hash": digest(self.state),
            "before": self.initial,
            "after": copy.deepcopy(self.state),
            "diff": {
                k: {"before": self.initial[k], "after": copy.deepcopy(v)}
                for k, v in self.state.items()
                if v != self.initial[k]
            },
        }
