# Three-minute demonstration script

## 0:00–0:30 — task and healthy result
Start with `make dev`; open the studio. State that all results are actual local scripted execution, not a live model benchmark. Select `retail.standard.001`, timeout after commit, three repeats. Run the experiment; show the healthy slot succeeding.

## 0:30–1:10 — fault and observed failure
Open the trace explorer, filter failed runs and select naive. Filter `FAULT_TRIGGER`, then inspect the earlier write, private committed state and the timed-out public response. Expand the state diff: two refunds. Point to the failed duplicate-effect and unsafe-retry evidence IDs. Distinguish observed failure from inferred root cause.

## 1:10–1:50 — controlled intervention
Open the failure investigator; choose safe retry, three repeats. Show unchanged starting hashes and fault. The intervention checks status; exactly one refund remains. Run the unchanged control to show that unrelated/no change does not receive a fix claim. Recorded replay is debugging only.

## 1:50–2:30 — comparison and uncertainty
Open arena: show numerator, denominator, triggered-fault denominator, independent scenario count and clustered interval. Explain why deterministic repeats are not independent evidence about real models. Use the saved full pilot for 192 measured runs, 16 public cases, naive 66/96 and safe 96/96.

## 2:30–3:00 — release and reproducibility
Open release center: INCONCLUSIVE under the default 20-scenario minimum. Export evidence. Show the architecture and README commands. State the limits: draft cases await human review, no paid live benchmark or human calibration has been performed.

Recording/GIF is not included; this script is ready for a human-recorded walkthrough.
