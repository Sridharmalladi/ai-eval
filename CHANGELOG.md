# Changelog

## CI lifecycle fix — 2026-12-21
- Investigated three historical failures: setup-uv cache pruning waited 300 seconds on a cache lock held by a background uv server. Test/build/browser steps had succeeded.
- Replaced detached workflow servers with a managed Python runner that checks API and UI readiness and terminates/reaps process groups even on failure.
- Preserved failed server/browser diagnostics as seven-day workflow artifacts; retained disabled uv caching.
- Added regression tests for server reaping and dead-server readiness.

## 0.2.0 — 2026-12-21
- Added versioned draft retail benchmark, typed scoped tools, independent state, policy checks and idempotency.
- Added explicit before/after-commit faults, native agent adapter protocol, scripted policies and bounded trace runner.
- Added durable SQLite queue, restart interruption detection, cancellation and experiment API.
- Added scenario-cluster comparison, fresh/recorded replay, three-state release gates and sanitized evidence exports.
- Added executable offline CLI and reproducible measured 192-run pilot.
- Added opt-in priced/approved live single-scenario execution with mocked HTTP coverage.
- Added separate human annotations and judge abstention/calibration utilities.
- Added responsive experiment/evidence/replay/arena/release/annotation/live/architecture UI and browser acceptance.
- Added native startup commands, architecture documentation and offline GitHub Actions.
- Human benchmark review, live acceptance and full Phase 5 research deliverables remain pending; see PROGRESS.md.

## 0.1.0 — 2026-12-21
- Added Phase 0 local foundation, SQLite revision, health API and React shell.
