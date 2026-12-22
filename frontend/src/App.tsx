import { useEffect, useState } from "react";
import { api } from "./api";
import { Connection } from "./Connection";
import { ModelControls } from "./ModelControls";
import { RunResults } from "./RunResults";
import { running, usd } from "./types";
import type {
  Model,
  Plan,
  PracticeQuestion,
  RequestInput,
  Rubric,
  Run,
  SavedRun,
} from "./types";
import "./App.css";

const initial: RequestInput = {
  mode: "generate",
  prompt: "",
  response: "",
  reference: "",
  source_models: [],
  judge_model: "",
  budget_usd: 0.25,
  example_id: null,
  practice_set: false,
};
function defaults(models: Model[]) {
  const sorted = [...models].sort(
    (a, b) =>
      Number(a.pricing.prompt) +
      Number(a.pricing.completion) -
      Number(b.pricing.prompt) -
      Number(b.pricing.completion),
  );
  const judge = sorted.find((m) => m.can_judge)?.id || "";
  return {
    judge_model: judge,
    source_models: sorted
      .filter((m) => m.id !== judge)
      .slice(0, 2)
      .map((m) => m.id),
  };
}
export default function App() {
  const [tab, setTab] = useState<"evaluate" | "saved">("evaluate");
  const [connected, setConnected] = useState(false);
  const [models, setModels] = useState<Model[]>([]);
  const [rubric, setRubric] = useState<Rubric | null>(null);
  const [examples, setExamples] = useState<PracticeQuestion[]>([]);
  const [form, setForm] = useState<RequestInput>(initial);
  const [compare, setCompare] = useState(false);
  const [plan, setPlan] = useState<Plan | null>(null);
  const [approved, setApproved] = useState(false);
  const [run, setRun] = useState<Run | null>(null);
  const [history, setHistory] = useState<SavedRun[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const active = running(run);
  const runId = run?.id;
  const runStatus = run?.status;

  useEffect(() => {
    let current = true;
    void (async () => {
      try {
        const [connection, criteria, questions] = await Promise.all([
          api<{ connected: boolean }>("/connection"),
          api<Rubric>("/rubric"),
          api<{ questions: PracticeQuestion[] }>("/examples"),
        ]);
        if (!current) return;
        setConnected(connection.connected);
        setRubric(criteria);
        setExamples(questions.questions);
        if (connection.connected) {
          const catalog = await api<{ models: Model[] }>("/model-catalog");
          if (current) {
            setModels(catalog.models);
            setForm((value) => ({ ...value, ...defaults(catalog.models) }));
          }
        }
      } catch (e) {
        if (current)
          setError(
            e instanceof Error
              ? e.message
              : "Could not reach the backend. Start the local app and reload.",
          );
      }
    })();
    return () => {
      current = false;
    };
  }, []);

  useEffect(() => {
    if (!runId || !runStatus || !["queued", "running"].includes(runStatus))
      return;
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout>;
    async function poll() {
      try {
        const updated = await api<Run>(`/runs/${runId}`);
        if (cancelled) return;
        setRun(updated);
        if (["queued", "running"].includes(updated.status))
          timer = setTimeout(() => void poll(), 800);
      } catch (e) {
        if (!cancelled)
          setError(
            e instanceof Error
              ? e.message
              : "Could not refresh this evaluation. Reopen it from saved evaluations.",
          );
      }
    }
    timer = setTimeout(() => void poll(), 500);
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [runId, runStatus]);

  function change<K extends keyof RequestInput>(
    key: K,
    value: RequestInput[K],
  ) {
    setForm((current) => ({ ...current, [key]: value }));
    setPlan(null);
    setApproved(false);
    setError("");
  }
  async function act(task: () => Promise<void>) {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await task();
    } catch (e) {
      setError(
        e instanceof Error
          ? e.message
          : "The request failed. Please try again.",
      );
    } finally {
      setBusy(false);
    }
  }
  async function refreshModels() {
    const catalog = await api<{ models: Model[] }>("/model-catalog");
    setModels(catalog.models);
    setForm((value) => ({ ...value, ...defaults(catalog.models) }));
    setPlan(null);
    setApproved(false);
    if (!catalog.models.length)
      setError(
        "No priced text models are available. If LIVE_MODEL_ALLOWLIST is set in .env, check its model IDs or leave it empty to browse available models.",
      );
  }
  function chooseJudge(judge: string) {
    const others = models.filter((m) => m.id !== judge);
    const first =
      form.source_models[0] !== judge ? form.source_models[0] : others[0]?.id;
    const second =
      form.source_models[1] !== judge && form.source_models[1] !== first
        ? form.source_models[1]
        : others.find((m) => m.id !== first)?.id;
    setForm((value) => ({
      ...value,
      judge_model: judge,
      source_models: [first, second].filter((x): x is string => !!x),
    }));
    setPlan(null);
    setApproved(false);
  }
  function chooseExample(id: string) {
    const sample = examples.find((e) => e.id === id);
    setForm((current) => ({
      ...current,
      example_id: id || null,
      practice_set: false,
      prompt: sample?.prompt || "",
      reference: sample?.reference || "",
    }));
    setPlan(null);
    setApproved(false);
  }
  async function estimate(event: React.FormEvent) {
    event.preventDefault();
    await act(async () => {
      const body = {
        ...form,
        source_models:
          form.mode === "paste"
            ? []
            : form.source_models.slice(0, compare ? 2 : 1),
      };
      setPlan(await api<Plan>("/plans", body));
      setApproved(false);
    });
  }
  const ready =
    connected &&
    !!form.judge_model &&
    (form.practice_set || !!form.prompt.trim()) &&
    (form.mode === "paste"
      ? !!form.response.trim()
      : !!form.source_models[0] && (!compare || !!form.source_models[1]));
  return (
    <div className="app">
      <header className="topbar">
        <a className="brand" href="#" onClick={() => setTab("evaluate")}>
          <span className="brand-mark" aria-hidden="true">
            e
          </span>
          AI Eval
        </a>
        <nav aria-label="Main navigation">
          <button
            className={tab === "evaluate" ? "active" : ""}
            onClick={() => setTab("evaluate")}
          >
            Evaluate
          </button>
          <button
            className={tab === "saved" ? "active" : ""}
            onClick={() =>
              void act(async () => {
                setHistory(await api<SavedRun[]>("/runs"));
                setTab("saved");
              })
            }
          >
            Saved evaluations
          </button>
        </nav>
        <span className="connection">
          {connected ? "Models connected" : "API key needed"}
        </span>
      </header>
      <main>
        <div className="page-heading">
          <div>
            <h1>
              {tab === "evaluate"
                ? "Ask once. Compare the answers."
                : "Saved evaluations"}
            </h1>
            <p>
              {tab === "evaluate"
                ? "Models answer your question. A separate reviewer scores the quality automatically."
                : "Reopen the answers, rubric, scores and reviewer feedback together."}
            </p>
          </div>
        </div>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        {notice && (
          <p role="status" className="notice">
            {notice}
          </p>
        )}
        {tab === "evaluate" ? (
          <>
            <Connection
              connected={connected}
              disabled={busy || active}
              onConnected={async () => {
                setConnected(true);
                await refreshModels();
              }}
              onDisconnected={() => {
                setConnected(false);
                setModels([]);
                setPlan(null);
                setApproved(false);
              }}
            />
            <div className="setup-grid">
              <section className="editor">
                <h2>What would you like to test?</h2>
                <form onSubmit={(event) => void estimate(event)}>
                  <fieldset disabled={busy || active}>
                    <div
                      className="mode-switch"
                      role="group"
                      aria-label="Answer source"
                    >
                      <button
                        type="button"
                        className={form.mode === "generate" ? "active" : ""}
                        onClick={() => {
                          change("mode", "generate");
                        }}
                      >
                        Generate answers
                      </button>
                      <button
                        type="button"
                        className={form.mode === "paste" ? "active" : ""}
                        onClick={() => {
                          setForm((value) => ({
                            ...value,
                            mode: "paste",
                            reference: value.example_id ? "" : value.reference,
                            practice_set: false,
                            example_id: null,
                          }));
                          setPlan(null);
                          setApproved(false);
                        }}
                      >
                        Paste an answer
                      </button>
                    </div>
                    {form.mode === "generate" && (
                      <>
                        <label htmlFor="practice-question">
                          Start with a practice question <span>Optional</span>
                        </label>
                        <select
                          id="practice-question"
                          value={form.example_id || ""}
                          disabled={form.practice_set}
                          onChange={(e) => chooseExample(e.target.value)}
                        >
                          <option value="">Write your own question</option>
                          {examples.map((e) => (
                            <option key={e.id} value={e.id}>
                              {e.category}: {e.name}
                            </option>
                          ))}
                        </select>
                        <label className="checkbox">
                          <input
                            type="checkbox"
                            checked={form.practice_set}
                            onChange={(e) => {
                              change("practice_set", e.target.checked);
                            }}
                          />
                          Run the full 8-question practice set
                        </label>
                        {form.practice_set && (
                          <p className="field-note">
                            Reasoning, grounded answers, instructions,
                            summaries, explanations, uncertainty and JSON. Each
                            question has an app-supplied reference. This is a
                            small practice set, not an official benchmark.
                          </p>
                        )}
                      </>
                    )}
                    {!form.practice_set && (
                      <>
                        <label htmlFor="question">Question</label>
                        <textarea
                          id="question"
                          rows={4}
                          maxLength={20000}
                          value={form.prompt}
                          onChange={(e) => {
                            setForm((value) => ({
                              ...value,
                              prompt: e.target.value,
                              reference: value.example_id
                                ? ""
                                : value.reference,
                              example_id: null,
                            }));
                            setPlan(null);
                            setApproved(false);
                          }}
                          placeholder="Ask a question or describe a task. The quality criteria are already set."
                          required
                        />
                      </>
                    )}
                    {form.mode === "paste" && (
                      <>
                        <label htmlFor="answer">AI answer</label>
                        <textarea
                          id="answer"
                          rows={5}
                          required
                          maxLength={40000}
                          value={form.response}
                          onChange={(e) => change("response", e.target.value)}
                          placeholder="Paste an existing model answer. The reviewer will score it automatically."
                        />
                      </>
                    )}
                    {!form.practice_set && !form.example_id && (
                      <details className="reference-input">
                        <summary>
                          Add a trusted reference <span>Optional</span>
                        </summary>
                        <label htmlFor="reference">
                          Reference or source material
                        </label>
                        <textarea
                          id="reference"
                          rows={3}
                          maxLength={20000}
                          value={form.reference}
                          onChange={(e) => change("reference", e.target.value)}
                          placeholder="Useful for checking specific facts. Without one, correctness is a provisional model judgment."
                        />
                      </details>
                    )}
                    <ModelControls
                      models={models}
                      judge={form.judge_model}
                      first={form.source_models[0] || ""}
                      second={form.source_models[1] || ""}
                      compare={compare}
                      mode={form.mode}
                      disabled={!connected || busy || active}
                      onJudge={chooseJudge}
                      onFirst={(value) => {
                        change("source_models", [
                          value,
                          ...form.source_models
                            .slice(1)
                            .filter((x) => x !== value),
                        ]);
                      }}
                      onSecond={(value) =>
                        change("source_models", [form.source_models[0], value])
                      }
                      onCompare={(value) => {
                        setCompare(value);
                        setPlan(null);
                        setApproved(false);
                      }}
                    />
                    {connected && (
                      <button
                        className="text-button"
                        type="button"
                        onClick={() => void act(refreshModels)}
                      >
                        Refresh available models
                      </button>
                    )}
                    <div className="budget-row">
                      <label htmlFor="budget">Maximum budget (USD)</label>
                      <input
                        id="budget"
                        type="number"
                        min=".01"
                        max="5"
                        step=".01"
                        value={form.budget_usd}
                        onChange={(e) =>
                          change("budget_usd", Number(e.target.value))
                        }
                      />
                    </div>
                    <button
                      className="primary"
                      type="submit"
                      disabled={!ready || busy || active}
                    >
                      {busy ? "Preparing…" : "Preview cost"}
                    </button>
                    <p className="privacy-note">
                      No inference starts until you approve the displayed
                      estimate.
                    </p>
                  </fieldset>
                </form>
                {plan && !active && (
                  <div className="approval">
                    <h3>Ready to evaluate</h3>
                    <p>
                      {plan.answers} answers · {plan.model_calls} model calls ·
                      conservative reservation{" "}
                      <strong>{usd(plan.reserved_usd)}</strong>
                    </p>
                    <p>{plan.notice}</p>
                    <label className="checkbox">
                      <input
                        type="checkbox"
                        checked={approved}
                        disabled={busy}
                        onChange={(e) => setApproved(e.target.checked)}
                      />
                      I approve sending this text to the model providers and a
                      budget up to {usd(plan.request.budget_usd)}.
                    </label>
                    <button
                      className="primary"
                      disabled={!approved || busy}
                      onClick={() =>
                        void act(async () => {
                          const started = await api<Run>("/runs", {
                            plan_id: plan.id,
                            approved: true,
                          });
                          setRun(started);
                          setPlan(null);
                          setApproved(false);
                        })
                      }
                    >
                      Run evaluation
                    </button>
                  </div>
                )}
              </section>
              <aside className="rubric-panel">
                <h2>The quality criteria are built in</h2>
                <p>
                  Every answer gets the same rubric. You don’t need to configure
                  requirements.
                </p>
                <ol>
                  {rubric?.criteria.map((c, i) => (
                    <li key={c.id}>
                      <span className="criterion-number">{i + 1}</span>
                      <div>
                        <h3>{c.name}</h3>
                        <p>{c.description}</p>
                      </div>
                    </li>
                  ))}
                </ol>
                <div className="rubric-scale">
                  <strong>Each dimension: 0–4</strong>
                  <p>
                    0 fails · 1 major problems · 2 partial · 3 mostly right · 4
                    fully meets the criterion
                  </p>
                </div>
                <p className="quiet">
                  The reviewer must quote the answer and explain each score. If
                  it can’t assess a criterion, it must say so. AI judgment can
                  be wrong, especially without a trusted reference.
                </p>
              </aside>
            </div>
            <RunResults
              key={run?.id || "empty"}
              run={run}
              onCancel={() =>
                void act(async () => {
                  const data = await api<{ notice: string }>(
                    `/runs/${run!.id}/cancel`,
                    {},
                  );
                  setNotice(data.notice);
                })
              }
            />
          </>
        ) : (
          <section className="saved-list" aria-label="Evaluation history">
            {!history.length ? (
              <div className="empty">
                <h2>No model evaluations yet.</h2>
                <p>
                  Connect a key, ask a question and run an evaluation to save
                  the scored answers here.
                </p>
                <button onClick={() => setTab("evaluate")}>
                  Start an evaluation
                </button>
              </div>
            ) : (
              history.map((item) => (
                <article key={item.id}>
                  <button
                    className="saved-item"
                    onClick={() =>
                      void act(async () => {
                        const saved = await api<Run>(`/runs/${item.id}`);
                        setRun(saved);
                        setForm(saved.request);
                        setCompare(saved.request.source_models.length > 1);
                        setPlan(null);
                        setTab("evaluate");
                      })
                    }
                  >
                    <strong>{item.prompt}</strong>
                    <span>
                      {item.completed}/{item.total} answers evaluated ·{" "}
                      {item.status} ·{" "}
                      {new Date(item.created_at).toLocaleString()}
                    </span>
                    <small>Reviewer: {item.judge_model}</small>
                  </button>
                  <button
                    className="delete"
                    disabled={["queued", "running"].includes(item.status)}
                    aria-label={`Delete evaluation: ${item.prompt}`}
                    onClick={() =>
                      void act(async () => {
                        await api<void>(
                          `/runs/${item.id}`,
                          undefined,
                          "DELETE",
                        );
                        setHistory(await api<SavedRun[]>("/runs"));
                        if (run?.id === item.id) setRun(null);
                      })
                    }
                  >
                    Delete
                  </button>
                </article>
              ))
            )}
          </section>
        )}
        <footer>
          AI Eval · Answer quality, scored by a separate model. Scores are
          provisional judgments, not guarantees of truth.
        </footer>
      </main>
    </div>
  );
}
