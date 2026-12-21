# Progress

## Phase 0 — completed 2026-12-21
- Python/FastAPI and React/TypeScript/Vite foundation with resolved lockfiles.
- Environment settings keep credentials server-side; local health endpoint and CORS restriction.
- SQLite WAL/foreign keys, initial Alembic revision, native startup and verification scripts.
- Verified on Apple Silicon: migration, 2 pytest tests, Ruff, frontend lint/typecheck/build, browser smoke with zero external browser requests.
- Runtime needs no key. Package/browser installation uses internet.
- Known warning: Starlette deprecates its httpx TestClient integration. Tests currently pass.
- Phase 1 onward pending. No benchmark scores, model runs or release decisions exist.

## Phase 1 — in progress
Refund vertical slice implemented with independent state, typed refund validation, permission checks, idempotency, remaining balance enforcement, event traces and final-state grades. 16 tests pass. Scripted safe recovery passes healthy/before/after commit examples; naive retry fails the post-commit duplicate check. These are synthetic deterministic examples, not model benchmark results. Full retail tools, versioned reviewed fixtures, persistence and UI remain pending; Phase 1 acceptance is not complete.
