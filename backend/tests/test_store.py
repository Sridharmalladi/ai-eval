from agentcrash.jobs.store import Store


def test_persistence_restart(tmp_path):
    url = f"sqlite:///{tmp_path}/lab.db"
    s = Store(url)
    record = s.create("experiment", {"seed": 42}, "running")
    s.engine.dispose()
    s = Store(url)
    s.interrupt_running()
    assert s.get(record["id"])["status"] == "interrupted"
    assert s.get(record["id"])["payload"]["seed"] == 42
