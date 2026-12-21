# Progress and acceptance status

Updated 2026-12-21. Public repository: https://github.com/Sridharmalladi/agentcrash . More than 20 distinct tested stages have been pushed today. See Git history for individual changes; no empty commits were used.

## Phase 0 — accepted
Monorepo, settings, SQLite WAL/foreign keys, Alembic revisions, health endpoint, React shell and lockfiles. App and browser open locally without keys or external runtime requests.

## Phase 1 — functionality implemented; review acceptance pending
Retail state, ten typed tools, permission boundary, refunds/replacements/approvals/tickets, scripted naive/safe adapters, observable trace and independent grading. Healthy cases succeed; duplicate/unsafe recovery is detected; fresh snapshots do not share mutations. Draft cases have not received the required human review, so reviewed-benchmark acceptance is not claimed.

## Phase 2 — implemented subset; live acceptance pending
Native OpenRouter adapter, model discovery and allowlist, pricing estimate/approval, concurrent conservative reservations, durable single-scenario live execution, four fault profiles and 24-case family splits. Mock HTTP and disabled-live tests pass. No paid live call was made. Full fault authoring, live matrix/CLI and bounded nonzero inference retries remain outside this iteration.

## Phase 3 — core offline acceptance passed
192-run public offline matrix (two configs × 16 compatible cases × two conditions × three repeats). Durable bounded worker, queued/running/completed/error status, cancellation tests, UI failure filters, trace, state diff and measured comparison. Scripted repetitions are not independent trials. Storage uses indexed JSON record envelopes rather than normalized event tables.

## Phase 4 — core offline acceptance passed
Naive ambiguous-write duplicate vs safe prevention, unchanged control, fresh-state and recorded-response replay, scenario-clustered paired intervals, release gate outcomes, sanitized exports, CLI and offline CI workflow. Default measured pilot gate is INCONCLUSIVE (16 independent cases < 20 minimum). Live rerun intervention and additional statistical metrics remain deferred.

## Phase 5 — partial; human study pending
Responsive working lab UI, annotation persistence, separate judge validation/abstention and binary calibration utilities, measured pilot report and self-contained README. No 30-example independent human pilot, automated judge execution, weighted ordinal/position bias study, second domain, GIF or demo video has been produced.

## Phase 6 — optional, not implemented
Independent ~120-case multi-domain research and prepaid multi-provider comparison require further reviewed data and explicit inference budgets.

## Verification
45 pytest tests passed after policy/limit regressions; Ruff and frontend lint/typecheck/build pass. Full browser workflow passed with zero external browser requests/errors and no mobile horizontal overflow. GitHub Actions offline acceptance passed for commit 5190a4a (run 50908549925); subsequent commits run the same workflow. One dependency warning remains: Starlette's httpx TestClient compatibility is deprecated. No benchmark values, human labels or live results are fabricated.

## Known limits
No promise of perfect backend behavior, exactly-once interrupted work, absolute billed-spend guarantees or zero-risk release decisions. The app binds localhost. Secrets, raw live traces and local annotations/exports remain gitignored.

## CI failure investigation — 2026-12-21
Historical failed runs 50907789876, 50908298632 and 50908451631 failed during setup-uv post-job cache pruning (300-second cache-lock timeout), after application checks had passed. Latest three runs before this fix were green with uv caching disabled. Managed CI server lifecycle now prevents detached background processes and checks both services; failure artifacts retain diagnostics. Local suite: 47 tests passed, Ruff and frontend lint/typecheck/build passed; managed browser acceptance passed and both server ports were closed after exit. Cloud confirmation for this change follows the pushed workflow run.
