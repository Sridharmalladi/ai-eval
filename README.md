# AgentCrash
Local agent reliability evaluation lab. Implementation contract: [AGENTCRASH_BUILD.md](AGENTCRASH_BUILD.md).

Phase 0 foundation only; simulator, experiments, model calls and evaluation are not implemented yet.

## Setup
Requires Python 3.11/3.12, uv and Node 24 LTS. Dependency installation requires internet; running the foundation uses only localhost.

```sh
uv sync --all-groups
cp .env.example .env
uv run alembic upgrade head
cd frontend
npm ci
npx playwright install chromium
```

From repository root, start API: `make dev`. In another terminal: `cd frontend && npm run dev`. Open http://127.0.0.1:5173. No API key required.

Checks: `make test` and `make lint`. With both servers running: `cd frontend && node tests/smoke.mjs`.

SQLite uses WAL and foreign keys. The initial migration establishes the Alembic revision; business tables arrive with subsequent phases. Secrets and local databases are ignored. No live inference exists yet.

Refund development slice is available as `agentcrash.retail.run_refund`; run `uv run pytest backend/tests/test_retail.py`. It is not yet connected to the UI and is not a completed benchmark.
