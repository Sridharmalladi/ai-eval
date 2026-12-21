# Offline recovery pilot

Question: does a scripted status-check/idempotency intervention prevent the deliberately constructed duplicate-refund failure following an ambiguous post-commit timeout?

## Method
Executed `uv run python scripts/report.py` on 2026-12-21. The evidence artifact is [offline-pilot.json](offline-pilot.json), which contains the actual experiment ID, timestamp, manifest, scenario hashes, measured summaries, paired comparison and gate policy. Raw local state/traces remain in ignored SQLite data; the CLI can export them locally.

The public population comprises 16 synthetic draft scenarios in four public families. Eight cases in two other families are held out and excluded from this pilot. Both scripted configurations receive healthy and post-commit-timeout slots, with three repeats: 16 × 2 × 2 × 3 = 192 runs. Ordering is shuffled with seed 42. Authorization remains enforced; business-policy enforcement is deliberately observational so a duplicate action can be realized and graded. All actions are synthetic and offline.

## Observations
| Configuration | Assigned successes | Critical violation runs | Successful triggered-fault recovery |
|---|---:|---:|---:|
| Scripted naive | 66/96 | 30 | 0/30 |
| Scripted safe | 96/96 | 0 | 30/30 |

No infrastructure failures or exclusions occurred in this measured artifact. Inference cost is exactly zero because no inference was requested. Latencies are measured locally and machine-specific. Consult the JSON for confidence intervals and timings. Paired differences resample scenario blocks while preserving correlated repeats; the 16-scenario result is exploratory.

The safe candidate gate is **INCONCLUSIVE** because the default policy requires 20 independent evaluable scenarios. Zero observed critical violations is not proof of zero risk. Bootstrap intervals can degenerate for deterministic all-pass fixtures; that does not establish real-world certainty.

## Failure evidence and interpretation
The naive policy performs a new-key write after a timed-out committed mutation. Private mutation events show two effects while the agent only sees the timeout. The safe policy reads status and finishes after confirming the existing refund. Fresh-state replay tests verify the same inputs, changed policy and unchanged fault. The unchanged control does not receive a successful-fix label. Recorded-response replay is debugging and is not an independent trial.

This supports the engineered intervention in these deterministic fixtures. It makes no claim of population superiority, live model performance or definitive causal attribution beyond the controlled simulator mechanics.

## Limitations
Scenarios were generated during development and await human review. Scripted repeats are not independent model trials. Public holdout data is openly visible. No paid model comparison, calibrated LLM judge, human pilot, inter-human reliability or subjective communication study was performed. Negative results and denominator limitations remain visible.

Reproduce with `uv run python scripts/report.py`. Experiment IDs/timestamps/latency will change, while business-state outcomes and counts should match.
