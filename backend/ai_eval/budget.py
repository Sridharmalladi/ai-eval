import asyncio
from decimal import Decimal


class BudgetExceeded(ValueError):
    pass


class Budget:
    def __init__(self, limit):
        self.limit = Decimal(str(limit))
        self.used = Decimal(0)
        self.reserved = Decimal(0)
        self.lock = asyncio.Lock()

    async def reserve(self, amount):
        amount = Decimal(str(amount))
        if not amount.is_finite() or amount < 0:
            raise ValueError("Invalid reservation")
        async with self.lock:
            if self.used + self.reserved + amount > self.limit:
                raise BudgetExceeded("Budget cannot cover another model call")
            self.reserved += amount
        return amount

    async def settle(self, amount, observed):
        async with self.lock:
            self.reserved -= amount
            self.used += amount if observed is None else Decimal(str(observed))
