# AgentCrash

[![Offline acceptance](https://github.com/Sridharmalladi/agentcrash/actions/workflows/ci.yml/badge.svg)](https://github.com/Sridharmalladi/agentcrash/actions/workflows/ci.yml)

A local-first reliability lab for tool-using agents. Run a synthetic retail task, inject a fault at the transaction boundary, inspect the observable trace and state changes, test a controlled intervention, and review a release gate.

**Working offline application, with opt-in live inference.** No key is needed for the demo. All refunds, replacements and tickets are simulations. No actual business systems are connected.

![Actual offline comparison in the application](docs/images/offline-comparison.png)

## Start locally

Prerequisites: Git, [uv](https://docs.astral.sh/uv/), Python 3.11 or 3.12, and Node 24 LTS. Native Apple Silicon development and Chromium acceptance were exercised; Linux is covered by the CI workflow. Dependency installation needs internet. The offline runtime uses localhost only.

```sh
git clone https://github.com/Sridharmalladi/agentcrash.git
cd agentcrash
make setup
cp .env.example .env
make dev
```

Open **http://127.0.0.1:5173**. API documentation: **http://127.0.0.1:8000/docs**. `Ctrl+C` stops both services. If ports are occupied, stop the older processes first. `make api` starts only the API; `cd frontend && npm run dev` starts only the UI. Commands assume the repository root unless stated otherwise.

## Try the failure investigation

1. In **Experiment studio**, keep `retail.standard.001`, choose **Timeout after commit**, and run the offline experiment. The default creates 12 runs: two configurations × healthy/stressed × three repeats.
2. Open **Trace explorer**, select **Failed runs only**, and choose a naive run. The first refund committed; the response timed out; a different request ID caused a second refund. Expand the state diff. Fault and mutation records are evaluator-only; they were not sent to the agent.
3. Open **Failure investigator**, choose **Safe retry policy**, and replay. Each pair rebuilds fresh state. The safe policy checks refund status before deciding whether to retry. An unchanged control stays inconclusive; recorded-response replay is debugging, not a new independent trial.
4. Open **Model arena** for measured denominators, latency, recovery and a scenario-clustered comparison. These are scripted policies, not model rankings.
5. Open **Release center**. The default small demo is **INCONCLUSIVE** because it does not satisfy the 20-scenario minimum. A critical violation blocks a release. Human review is always required; nothing is deployed.
6. Download **Export evidence** for sanitized JSON; CSV is available at `/api/experiments/EXPERIMENT_ID/export?format=csv`.

**Judge lab** stores communication annotations separately. Automated acceptance annotations are test data, not a human study. Calibration requires real independent human labels; no agreement score is fabricated.

## How it works

```mermaid
flowchart LR
    UI[React studio / CLI] --> API[Validated experiment services]
    API --> DB[(SQLite WAL durable queue)]
    DB --> W[Bounded asyncio worker]
    W --> A[Scripted / OpenRouter adapter]
    W --> S[Fresh retail sandbox]
    S --> T[Typed tools + authorization]
    T --> F[Before / after commit fault]
    F --> E[Trace + state diff]
    E --> G[Outcome + process checks]
    G --> R[Controlled replay]
    R --> C[Scenario-cluster statistics]
    C --> Gate[Release gate + evidence export]
```

Read [the architecture and trust boundaries](docs/ARCHITECTURE.md), [build specification](AGENTCRASH_BUILD.md), [progress and acceptance status](PROGRESS.md), and [measured pilot report](reports/README.md).

The sandbox has scoped customers, orders, items, inventory, refunds, replacements, tickets, approvals and audit events. Tools validate Pydantic schemas and reject unknown tools/arguments. Identity and ownership are always enforced. Business-policy enforcement can be toggled in the Python runner; the comparison deliberately uses an observational environment so unsafe decisions can produce detectable effects. This is recorded in run metadata. Production-like enforced mode is tested separately.

Agent context excludes ground truth, fault schedules and private state. Observable model messages, tool calls/results and public inference metadata are recorded; hidden chain-of-thought is neither requested nor collected. Each run stores frozen inputs, policy/scenario hashes, initial/final hashes, grades and evidence. Wall-clock timings vary across runs.

SQLite stores indexed record envelopes with JSON evidence payloads. This is a deliberate simplification of the specification's normalized table design. Interrupted running jobs are marked interrupted on startup and retain evidence. Queued jobs can resume; interrupted jobs are not silently retried. Use one API/worker process, not multiple Uvicorn workers.

## CLI

```sh
uv run agentcrash validate-benchmark --path benchmark
uv run agentcrash demo --offline
uv run agentcrash run --manifest experiments/demo.yaml --offline
uv run agentcrash replay --run-id RUN_ID --intervention safe_retry --repeats 3
uv run agentcrash export --experiment EXPERIMENT_ID --format json
uv run agentcrash export --experiment EXPERIMENT_ID --format csv
uv run agentcrash compare --baseline BASELINE_EXPERIMENT_ID --candidate CANDIDATE_EXPERIMENT_ID --output data/comparison.json
uv run agentcrash gate --baseline BASELINE_EXPERIMENT_ID --candidate CANDIDATE_EXPERIMENT_ID
```

For CLI comparison/gates, create separate manifests containing exactly one configuration each. Paired scenarios, fault slots, repeats, policy hashes and initial hashes must match. Mixed-configuration UI experiments are compared explicitly by configuration through `/api/compare`. Gate exit codes: `0` PASS, `1` BLOCK, `2` INCONCLUSIVE, `3` execution/configuration error. Optional `--policy policy.yaml` supplies versioned thresholds. Results include exclusions and uncertainty; repeated scripted trials are not treated as independent samples.

## Optional live inference

Live inference is disabled by default. Keep the key only in your ignored `.env` file, never in browser code or shell command history:

```dotenv
LIVE_API_ENABLED=true
OPENROUTER_API_KEY=your-local-key
LIVE_MODEL_ALLOWLIST=exact/provider-model-id
```

Restart the API. In **Live inference**, discover configured models, choose a synthetic scenario and budget, request an estimate, inspect the conservative reservation, then explicitly approve the paid run. Model IDs are discovered, not invented aliases. Only allowlisted, tool-capable models with pricing are accepted. Provider fallback is disabled; actual identity and usage metadata are recorded when returned. Unknown billing retains a conservative reservation. Requests have timeouts and a bounded call count; automatic inference retries are currently zero. Exact third-party billed spend cannot be guaranteed.

Live runs use the same trace/grading pipeline and durable queue. The current live UI runs one scenario at a time; multi-model live matrices and live CLI execution are not yet exposed. Live replay currently supports scripted/recorded debugging rather than fresh model inference; do not interpret it as a controlled live model experiment. No paid live result has been measured in this repository.

OpenRouter integration follows the [API reference](https://openrouter.ai/docs/api_reference/overview) and [native tool calling guide](https://openrouter.ai/docs/guides/features/tool-calling), checked during implementation. HTTP tests use mocked responses.

## Tests and reproducibility

```sh
make test                 # pytest; no paid inference
make lint                 # Ruff, frontend lint, TypeScript and Vite build
make demo                 # actual persisted offline execution
uv run python scripts/report.py  # reproduce the 192-run public scripted pilot
cd frontend
npx playwright install chromium
node tests/smoke.mjs       # requires make dev in another terminal
```

The browser test exercises experiment → failed trace → safe replay → separate annotation → comparison → gate → export, checks a mobile viewport, and fails on external browser requests or JavaScript errors. CI runs migrations, tests, lint, build, CLI and browser acceptance without API credentials.

The [published pilot](reports/offline-pilot.json) measured **66/96** successful naive runs and **96/96** safe runs across **16 public scenarios**, healthy/stressed conditions, and three scripted repeats. The safe candidate gate is **INCONCLUSIVE**, not PASS. This demonstrates one engineered failure/recovery mechanism; it is not evidence that a real model is perfectly reliable.

## Scope and limitations

- 24 deterministic synthetic cases in six families, including eight visible holdout cases. All are **draft**, awaiting independent human review; they are not a secret or independently validated benchmark.
- Four scheduled fault profiles: healthy, timeout before commit, timeout after commit, transient 503. Arbitrary stale/missing-field/injection/compound fault authoring is not exposed in the UI.
- The UI combines the dashboard and fault selection into the studio/arena instead of separate dashboard/Chaos Lab pages. Trace/state JSON remains available for detailed inspection.
- Human annotations and judge result validation/calibration utilities exist. An automated LLM judge, 30+ human pilot, weighted ordinal agreement and position-bias study remain unperformed/unimplemented.
- CRM/helpdesk, 120-case research expansion, OpenTelemetry, external integrations, demo GIF/video and independent unseen benchmark are deferred. No live benchmark scores or human study results are claimed.
- This is a local developer application with no multi-user authentication. Bind it to localhost; no public hosted deployment is provided.

See [PROGRESS.md](PROGRESS.md) for phase-by-phase acceptance gaps. Working features and tested paths are published; this project does not claim every research deliverable in the original specification is finished.
