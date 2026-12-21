import asyncio

from agentcrash.jobs.store import Store
from agentcrash.jobs.worker import Manifest, Worker


def test_durable_worker(tmp_path):
    async def exercise():
        s = Store(f"sqlite:///{tmp_path}/jobs.db")
        w = Worker(s)
        exp = w.submit(Manifest(scenario_ids=["retail.standard.001"], repeats=1))
        w.start()
        for _ in range(100):
            await asyncio.sleep(0.01)
            if s.get(exp["id"])["status"] == "completed":
                break
        assert s.get(exp["id"])["status"] == "completed"
        assert len(s.list("run", exp["id"])) == 4
        cancelled = w.submit(Manifest(scenario_ids=["retail.standard.001"]))
        w.cancel(cancelled["id"])
        assert all(r["status"] == "cancelled" for r in s.list("run", cancelled["id"]))
        await w.close()

    asyncio.run(exercise())
