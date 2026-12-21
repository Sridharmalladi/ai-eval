# AgentCrash

AgentCrash tests how an AI agent handles mistakes and unexpected failures before you trust it with real work.

It uses a pretend online store. You give an agent a task, such as refunding a damaged order, then see what happens when something goes wrong. All orders, payments, and refunds are simulated.

The free demo uses two scripted agents, so you can try the app without an AI account or API key.

![AgentCrash showing a comparison between two agents](docs/images/offline-comparison.png)

## A simple example

A refund goes through, but the store's tool returns a timeout. The agent cannot tell whether the refund worked.

- The **naive agent** tries again with a new request. The customer gets refunded twice.
- The **safe agent** checks the refund status first. The customer gets one refund.

AgentCrash shows the steps each agent took, what changed in the store, and which checks passed or failed. You can rerun the task with a different approach and compare the results.

## How the agent works

An agent chooses its next action from the information it has received. It can use store tools to check an order, request approval, or issue a refund.

```mermaid
flowchart LR
    Task[Customer request] --> Agent[Agent chooses an action]
    Agent --> Tools[Store tools]
    Tools --> Reply[Result or error]
    Reply --> Agent
    Agent --> Finish[Final response]
```

The agent sees tool responses, including errors. It does not see the hidden fault settings or the evaluator's private records. Separate checks inspect the actual store records to decide whether the task was done correctly.

## How the app works

```mermaid
flowchart TD
    Browser[Browser: choose a task and fault] --> API[Python API: validate and queue the test]
    API --> Worker[Worker: run the agent]
    Worker --> Store[Simulated store: tools and injected failures]
    Store --> Checks[Checks: inspect actions and final records]
    Checks --> Database[(SQLite: save steps and results)]
    Database --> Results[Browser: inspect and compare results]
    Worker -. Optional paid AI calls .-> OpenRouter[OpenRouter]
```

The interface uses React. The backend uses Python and FastAPI. Everything except optional AI calls runs on your computer. Each test starts with its own fresh copy of the store.

## Run it

Install [uv](https://docs.astral.sh/uv/), Python 3.11 or 3.12, and Node.js 24 first. Then run:

```sh
git clone https://github.com/Sridharmalladi/agentcrash.git
cd agentcrash
make setup
cp .env.example .env
make dev
```

Open **http://127.0.0.1:5173**. Press `Ctrl+C` in the terminal to stop the app. Installation needs internet; the free demo does not.

## Try it

1. In **Experiment studio**, keep the default task, choose **Timeout after commit**, and click **Run offline experiment**. This means the refund happens before the error is returned.
2. In **Trace explorer**, select **Failed runs only** to see what went wrong. In **Failure investigator**, replay the task with **Safe retry policy**.
3. Use **Model arena** to compare results, **Release center** to check whether there is enough evidence to approve a change, or **Export evidence** to download the results.

A release check can pass, block a change, or say **INCONCLUSIVE** when there is not enough evidence. It never deploys an agent automatically.

## What the results mean

The [included example results](reports/offline-pilot.json) contain 192 scripted runs across 16 tasks: the naive agent passed 66 of 96 runs, and the safe agent passed 96 of 96. The release decision was **INCONCLUSIVE** because the default minimum is 20 tasks.

These results demonstrate the simulated failure and recovery. They do not measure a real AI model. The 24 included test cases still need independent human review, and no paid AI benchmark or human evaluation study has been completed.

<details>
<summary>Optional: use a real AI model</summary>

In your local `.env` file, set `LIVE_API_ENABLED=true`, add your `OPENROUTER_API_KEY`, and set `LIVE_MODEL_ALLOWLIST` to the exact model ID you want to use. Restart the app.

Open **Live inference**, choose a model and task, review the cost estimate, and approve the run. This sends the simulated task to an external provider and may cost money. Keep your key private. Live runs currently support one task at a time; fresh live-model replay is not available.

</details>

<details>
<summary>Developer commands</summary>

```sh
make test                         # Backend tests
make lint                         # Code checks and frontend build
make demo                         # Run the free demo from the terminal
uv run python scripts/report.py   # Reproduce the included example results
uv run python scripts/ci_smoke.py # Run browser checks; stop make dev first
uv run agentcrash --help           # More terminal commands
```

Install Chromium once with `cd frontend && npx playwright install chromium` before running browser checks. API documentation is available at http://127.0.0.1:8000/docs while the app is running.

This is a local development app. Keep it on localhost; it has no multi-user sign-in. Human review scores can be saved in **Judge lab**, but automated judge evaluation and extra business domains are not implemented.

</details>
