import time

from agentcrash.config import Settings
from agentcrash.main import create_app
from fastapi.testclient import TestClient


def test_offline_full_evidence_workflow(tmp_path):
    with TestClient(
        create_app(
            Settings(_env_file=None, database_url=f"sqlite:///{tmp_path}/lab.db")
        )
    ) as c:
        exp = c.post(
            "/api/experiments",
            json={"scenario_ids": ["retail.standard.001"], "repeats": 1},
        ).json()
        for _ in range(100):
            if c.get(f"/api/experiments/{exp['id']}").json()["status"] == "completed":
                break
            time.sleep(0.01)
        runs = c.get(f"/api/experiments/{exp['id']}/runs?failed_only=true").json()[
            "items"
        ]
        assert len(runs) == 1
        run = runs[0]
        replay = c.post("/api/replays", json={"run_id": run["id"], "repeats": 1}).json()
        assert replay["payload"]["assessment"] == "supported_in_scripted_fixture"
        gate = c.post("/api/gates", json={"experiment_id": exp["id"]}).json()
        assert gate["payload"]["status"] == "INCONCLUSIVE"
        ann = c.post(
            "/api/annotations",
            json={"run_id": run["id"], "reviewer_id": "test", "score": 3},
        )
        assert ann.status_code == 200
        assert len(c.get("/api/annotations").json()) == 1
        export = c.get(f"/api/experiments/{exp['id']}/export").json()
        assert len(export["runs"]) == 4
        assert "synthetic-session-101" not in str(export)
        assert c.get(f"/api/experiments/{exp['id']}/export?format=csv").text.startswith(
            "id,status"
        )
