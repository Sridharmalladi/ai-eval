# Architecture

```mermaid
flowchart TD
    UI[React experiment studio] --> API[FastAPI validation / OpenAPI]
    CLI[Python CLI] --> Service[Shared experiment services]
    API --> Service
    Service --> Queue[(SQLite WAL durable records)]
    Queue --> Worker[Single asyncio worker / bounded concurrency]
    Worker --> Agent[AgentAdapter protocol]
    Agent --> Script[Deterministic scripted policy]
    Agent -. Explicit live opt-in .-> OR[OpenRouter native tool calls]
    OR --> Budget[Locked reservation ledger]
    Worker --> Sandbox[Fresh synthetic Northstar state]
    Sandbox --> Auth[Typed allowlisted tools / scoped identity]
    Auth --> Fault[Ordered occurrence / before-or-after-commit fault]
    Fault --> Trace[Observable trace / private mutation evidence]
    Trace --> Grader[Independent final-state and process predicates]
    Grader --> Queue
    Queue --> Replay[Fresh-state paired intervention / recorded debugging]
    Replay --> Stats[Scenario-cluster bootstrap / measured denominators]
    Stats --> Gate[PASS / BLOCK / INCONCLUSIVE]
    Gate --> Export[Sanitized JSON evidence / CSV]
    UI --> Human[Separate human annotation records]
```

## Trust boundaries
The agent receives only the user request, tool schemas, its observable decisions and model-visible tool results. The evaluator sees canonical state, mutation records and actual fault triggers. No hidden reasoning is requested or recorded. All retail actions are in-memory synthetic transactions; each run starts from a fresh deep copy. SQLite persists completed evidence and queue status. A stopped running job is marked interrupted on restart; processing is not exactly once.

The current storage model uses indexed typed record envelopes with immutable evidence payloads rather than one SQL table per event. JSON records retain scenario, policy, hashes, grades and trace together. This keeps the local installation small but is a departure from the normalized table proposal in the build specification.

## Reproducibility
Scenario JSON, policy text, repeat slot and seed are stored with each run. The initial/final canonical SHA-256 hashes and table-level state diff identify matching inputs and outcomes. Wall-clock timestamps and measured latency naturally vary; deterministic business states and grades are reproducible. Scripted repeats are debugging repetitions, not independent evidence of model reliability. Open holdout families are visible in the public repository.

## Known boundaries
The OpenRouter adapter is opt-in and mock tested; the matrix path schedules scripted configurations, while an approved priced live estimate can queue a single live scenario. Additional fault types, CRM/helpdesk and an independently reviewed benchmark are not implemented. No human calibration set or paid live benchmark has been collected. No application can honestly promise a perfect backend or zero failure risk.
