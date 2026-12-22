# AI Eval

Ask a question, choose AI models, and compare the quality of their answers. A separate reviewer model scores every answer using five built-in criteria. You do not need to write evaluation requirements.

![AI Eval workspace](docs/images/evaluation.png)

## Get started

Install [uv](https://docs.astral.sh/uv/), Python 3.11 or 3.12, and Node.js 24. Then:

```sh
git clone https://github.com/Sridharmalladi/ai-eval.git
cd ai-eval
make setup
cp .env.example .env
make dev
```

Open **http://127.0.0.1:5173** and connect your [OpenRouter API key](https://openrouter.ai/keys). The key stays in the backend session, not browser storage, saved evaluations, or exports. Connecting validates the key and loads current models; it does not generate answers or incur inference charges.

1. Write a question, select a practice question, or run the eight-question practice set.
2. Choose one or two answer models and a different reviewer model.
3. Preview the cost and approve the run. The app generates and evaluates the answers automatically.
4. Compare scores, read the reasons and quoted evidence, or reopen/export saved evaluations.

Already have an AI answer? Switch to **Paste an answer**. It gets the same automatic evaluation; no custom requirements are needed.

## What gets scored?

| Criterion | What the reviewer checks |
|---|---|
| Correctness | Are the facts and reasoning correct? |
| Relevance | Does it answer the question? |
| Completeness | Does it cover the important parts? |
| Clarity | Is it understandable and appropriately concise? |
| Instruction following | Does it follow the requested format and constraints? |

Each criterion is scored from **0** (fails) to **4** (fully meets it), with an explanation and a quote from the answer. The overall score is the average of assessed criteria; missing judgments stay unscored. Coverage and failed requests are shown alongside scores.

The reviewer is not told which model wrote the answer. The same rubric and reviewer are used for all models in a comparison. Reference answers help the reviewer but are not sent to the models generating answers.

## Practice questions and limitations

Eight app-authored questions cover reasoning, grounded answers, summarization, instructions, explanations, uncertainty and JSON. References and the rubric are supplied automatically. This is a small **practice set**, not an official benchmark, calibrated leaderboard, or claim that a model is universally better.

AI judging can be wrong. Without a trusted reference, correctness is a provisional judgment from the reviewer's knowledge—not independent fact-checking. One reviewer can be biased, and repeated runs can differ. Inspect the answer and evidence before relying on a score.

## How it works

```mermaid
flowchart LR
    Question[Question or practice set] --> Answers[Selected models generate answers]
    Answers --> Reviewer[Separate model applies built-in rubric]
    Pasted[Pasted answer] --> Reviewer
    Reviewer --> Results[Scores, evidence and improvements]
    Results --> Saved[(Saved locally in SQLite)]
```

The browser uses React and the backend uses FastAPI. Inference runs through OpenRouter; evaluations stay in local SQLite. Model IDs, pricing and supported features come from the provider's current catalog. You can browse different models without editing an allowlist.

You approve a budget before inference. The estimate reserves for generation and judging, including the full practice set. No new call starts if the budget cannot cover its reservation. Failed calls can still be billed; actual provider billing can differ from estimates. A failed or malformed evaluation never receives a fabricated score. **Stop new calls** keeps partial results; an in-flight call may still finish and be billed.

<details>
<summary>Developer setup and tests</summary>

Keys entered in the UI last for the backend session. To keep one across restarts, set `OPENROUTER_API_KEY` and `LIVE_API_ENABLED=true` in your ignored `.env`. An optional `LIVE_MODEL_ALLOWLIST` can restrict model choices; leave it empty to browse all compatible priced text models.

```sh
make test   # Backend tests, including mocked provider workflows
make lint   # Lint, TypeScript checks and frontend build
make smoke  # Browser workflow using a local HTTP provider fixture
```

Stop `make dev` before `make smoke`. Install Chromium once with `cd frontend && npx playwright install chromium`. Browser tests use an isolated database and a local mock provider; their fixture scores are not live benchmark results. No paid calls run in CI. Live model quality has not been measured in this repository.

The CLI uses the same running backend and connection:

```sh
uv run ai-eval models
uv run ai-eval rubric
uv run ai-eval evaluate --question "Your question" --models MODEL_A MODEL_B --judge REVIEWER_MODEL --budget-usd 0.25
```

The last command only estimates. Add `--approve` to run up to that budget. Use `--answer "Existing answer"` instead of `--models` for pasted answers, or `--practice-set` instead of `--question` for the built-in set. Model IDs must come from `ai-eval models`; none are hardcoded aliases.

API documentation: http://127.0.0.1:8000/docs. The earlier text-checking API remains available for compatibility, but the main app and CLI use automatic model evaluation. Keep the app on localhost; it has no multi-user sign-in. Avoid sending sensitive data to external providers.

</details>
