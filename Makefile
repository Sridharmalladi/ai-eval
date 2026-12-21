setup:
	uv sync --all-groups
	cd frontend && npm ci
dev:
	uv run python scripts/dev.py
api:
	uv run uvicorn ai_eval.main:app --host 127.0.0.1 --port 8000
test:
	uv run pytest
lint:
	uv run ruff check backend scripts
	cd frontend && npm run lint && npm run build
smoke:
	uv run python scripts/ci_smoke.py
