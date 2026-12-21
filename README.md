# AI Eval

A simple workspace for checking AI answers. Paste a prompt and response, add any requirements, and see what the answer gets right or misses.

![AI Eval workspace](docs/images/evaluation.png)

## How to use it

1. Paste what you asked and what the AI answered.
2. Optionally add a reference answer, required phrases, a word limit, or a JSON requirement.
3. Click **Evaluate response**. Each result explains what was checked and why it passed or needs attention.

You can reopen saved evaluations, delete them, or export the results. **Try an example** loads a sample answer you can evaluate yourself.

## What gets evaluated?

**Free local checks** look for required or unwanted text, check JSON, count words, and compare wording with a reference. Different wording is marked for review, not called factually wrong. These checks do not judge meaning or prove accuracy.

**Optional AI review** asks a reviewer model about relevance, following instructions, clarity, and alignment with your reference. It gives reasons, quoted evidence, and suggested improvements. AI feedback can be wrong and does not independently verify facts.

The app evaluates answer quality. It does not benchmark model speed or simulate business tasks.

## Run locally

Install [uv](https://docs.astral.sh/uv/), Python 3.11 or 3.12, and Node.js 24. Then:

```sh
git clone https://github.com/Sridharmalladi/ai-eval.git
cd ai-eval
make setup
cp .env.example .env
make dev
```

Open **http://127.0.0.1:5173**. Press `Ctrl+C` to stop. Local checks need no AI account or API key. Evaluations are stored on your computer in SQLite.

## How it works

```mermaid
flowchart LR
    Input[Prompt + AI response] --> API[Python API]
    API --> Checks[Text and format checks]
    Checks --> Saved[(Saved evaluation)]
    Saved --> UI[Results with explanations]
    API -. Only with approval .-> Reviewer[Optional AI reviewer]
    Reviewer --> Saved
```

The interface uses React; the backend uses FastAPI. Each evaluation keeps the original input, requirements, and results together. There are no autonomous agents or tool-execution workflows.

<details>
<summary>Set up optional AI review</summary>

In your local `.env`, enable `LIVE_API_ENABLED`, set `OPENROUTER_API_KEY`, and put an exact reviewer model ID in `LIVE_MODEL_ALLOWLIST`. Restart the app.

Evaluate an answer first, then open **Get an AI review**. Load your configured models, choose one, and review the cost estimate before approving. The UI allows up to $0.25 per approved review. Your prompt, response, and reference are sent to the provider. Billing can differ from estimates; failed or invalid responses may still be billed. A failed review never receives a made-up score.

Keep keys private and avoid sending sensitive text. Local checks do not contact external services. Real paid reviews have not been benchmarked in this repository.

</details>

<details>
<summary>Developer commands</summary>

```sh
make test      # Backend tests
make lint      # Lint, TypeScript checks, and frontend build
make smoke     # Start temporary servers, test the UI, then stop them
```

Before `make smoke`, stop `make dev` and install Chromium with `cd frontend && npx playwright install chromium`.

The CLI accepts a JSON file: `uv run ai-eval --input answer.json`. The file must contain `prompt` and `response`; it can also include `reference`, `required_phrases`, `forbidden_phrases`, `output_format` (`text` or `json`), and `max_words`.

API documentation: http://127.0.0.1:8000/docs while running. This is a localhost app with no multi-user sign-in. Earlier versions remain available in Git history. Existing local databases are left untouched.

</details>
