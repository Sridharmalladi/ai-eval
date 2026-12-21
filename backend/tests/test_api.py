import time

from agentcrash.config import Settings
from agentcrash.main import create_app
from fastapi.testclient import TestClient


def test_experiment_api(tmp_path):
    app = create_app(
        Settings(_env_file=None, database_url=f"sqlite:///{tmp_path}/api.db")
    )
    with TestClient(app) as c:
        assert len(c.get("/api/scenarios").json()) == 24
        manifest = {"scenario_ids": ["retail.standard.001"], "repeats": 1}
        assert (
            c.post("/api/experiments/estimate", json=manifest).json()["run_count"] == 4
        )
        ident = c.post("/api/experiments", json=manifest).json()["id"]
        for _ in range(100):
            result = c.get(f"/api/experiments/{ident}").json()
            if result["status"] == "completed":
                break
            time.sleep(0.01)
        assert result["status"] == "completed"
        runs = c.get(f"/api/experiments/{ident}/runs").json()
        assert runs["total"] == 4
        assert c.get(f"/api/runs/{runs['items'][0]['id']}/events").json()["total"] > 0
        assert c.get("/api/runs/missing").status_code == 404
