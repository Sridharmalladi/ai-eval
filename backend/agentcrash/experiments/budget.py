import asyncio
from decimal import Decimal


class BudgetExhausted(ValueError):
    pass


class Budget:
    """Conservative reservation ledger; ambiguous billing retains full reservation."""

    def __init__(self, limit):
        self.limit = Decimal(str(limit))
        self.reserved = Decimal(0)
        self.used = Decimal(0)
        self.lock = asyncio.Lock()

    async def reserve(self, amount):
        amount = Decimal(str(amount))
        if amount < 0 or not amount.is_finite():
            raise ValueError("Invalid reservation")
        async with self.lock:
            if self.used + self.reserved + amount > self.limit:
                raise BudgetExhausted("Budget cannot cover next call")
            self.reserved += amount
        return amount

    async def settle(self, reservation, observed=None):
        async with self.lock:
            self.reserved -= reservation
            self.used += (
                reservation
                if observed is None
                else max(Decimal(0), Decimal(str(observed)))
            )
