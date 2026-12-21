setup:
	uv sync --all-groups
	cd frontend && npm ci
dev:
	uv run uvicorn agentcrash.main:app --host 127.0.0.1 --port 8000
test:
	uv run pytest
lint:
	uv run ruff check backend
	cd frontend && npm run lint && npm run build
