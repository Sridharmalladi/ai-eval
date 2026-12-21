setup:
	uv sync --all-groups
	cd frontend && npm ci
	uv run alembic upgrade head
dev:
	uv run python scripts/dev.py
api:
	uv run uvicorn agentcrash.main:app --host 127.0.0.1 --port 8000
test:
	uv run pytest
lint:
	uv run ruff check backend scripts
	cd frontend && npm run lint && npm run build
demo:
	uv run agentcrash demo --offline
smoke:
	cd frontend && node tests/smoke.mjs
