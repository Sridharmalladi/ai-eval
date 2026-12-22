import asyncio

from ai_eval.budget import Budget, BudgetExceeded


def test_simultaneous_reservations_cannot_oversubscribe():
    async def check():
        ledger = Budget(0.1)
        result = await asyncio.gather(
            ledger.reserve(0.07), ledger.reserve(0.07), return_exceptions=True
        )
        assert sum(isinstance(x, BudgetExceeded) for x in result) == 1
        assert float(ledger.reserved) == 0.07
        await ledger.settle(ledger.reserved, None)
        assert float(ledger.used) == 0.07
        try:
            await ledger.reserve(0.04)
        except BudgetExceeded:
            pass
        else:
            raise AssertionError("Unknown billed cost must retain its reservation")

    asyncio.run(check())
