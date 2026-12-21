import { useEffect, useState } from "react";
import { api } from "./api";
import { Results } from "./Results";
import type { Evaluation, EvaluationInput, SavedEvaluation } from "./types";
import "./App.css";

const blank: EvaluationInput = {
  prompt: "",
  response: "",
  reference: "",
  required_phrases: [],
  forbidden_phrases: [],
  output_format: "text",
  max_words: null,
};
const example: EvaluationInput = {
  prompt:
    "Using the reference, explain photosynthesis in one sentence. Mention sunlight and oxygen.",
  response:
    "Photosynthesis lets plants turn water and carbon dioxide into food using sunlight.",
  reference:
    "Plants use sunlight to turn water and carbon dioxide into sugars, releasing oxygen.",
  required_phrases: ["sunlight", "oxygen"],
  forbidden_phrases: [],
  output_format: "text",
  max_words: 30,
};
export default function App() {
  const [tab, setTab] = useState<"evaluate" | "saved">("evaluate");
  const [input, setInput] = useState<EvaluationInput>(blank);
  const [required, setRequired] = useState("");
  const [forbidden, setForbidden] = useState("");
  const [result, setResult] = useState<Evaluation | null>(null);
  const [history, setHistory] = useState<SavedEvaluation[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [connected, setConnected] = useState(false);
  useEffect(() => {
    const abort = new AbortController();
    fetch("/api/health", { signal: abort.signal })
      .then((r) => {
        if (!r.ok) throw new Error();
        return r.json();
      })
      .then(() => setConnected(true))
      .catch((e) => {
        if (e.name !== "AbortError") setConnected(false);
      });
    return () => abort.abort();
  }, []);
  function change<K extends keyof EvaluationInput>(
    key: K,
    value: EvaluationInput[K],
  ) {
    setInput((current) => ({ ...current, [key]: value }));
    setResult(null);
    setError("");
  }
  function load(data: EvaluationInput) {
    setInput(data);
    setRequired(data.required_phrases.join("\n"));
    setForbidden(data.forbidden_phrases.join("\n"));
    setError("");
  }
  async function act(task: () => Promise<void>) {
    setBusy(true);
    setError("");
    try {
      await task();
      setConnected(true);
    } catch (e) {
      setError(
        e instanceof Error
          ? e.message
          : "Could not complete the request. Please try again.",
      );
    } finally {
      setBusy(false);
    }
  }
  const phrases = (value: string) =>
    value
      .split("\n")
      .map((s) => s.trim())
      .filter(Boolean);
  async function evaluate(event: React.FormEvent) {
    event.preventDefault();
    await act(async () => {
      const evaluated = await api<Evaluation>("/evaluations", {
        ...input,
        required_phrases: phrases(required),
        forbidden_phrases: phrases(forbidden),
      });
      setResult(evaluated);
      setInput(evaluated.input);
    });
  }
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
                setHistory(await api<SavedEvaluation[]>("/evaluations"));
                setTab("saved");
              })
            }
          >
            Saved evaluations
          </button>
        </nav>
        <span className="connection">
          {connected ? "Local workspace" : "Connecting to backend…"}
        </span>
      </header>
      <main>
        <div className="page-heading">
          <div>
            <h1>
              {tab === "evaluate"
                ? "Evaluate an AI response"
                : "Saved evaluations"}
            </h1>
            <p>
              {tab === "evaluate"
                ? "Check an AI response against what you actually asked for."
                : "Revisit the response, requirements, and results together."}
            </p>
          </div>
          {tab === "evaluate" && (
            <button
              className="subtle"
              disabled={busy}
              onClick={() => {
                load(example);
                setResult(null);
              }}
            >
              Try an example
            </button>
          )}
        </div>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        {tab === "evaluate" ? (
          <div className="workspace">
            <section className="editor" aria-labelledby="input-title">
              <div className="section-heading">
                <div>
                  <h2 id="input-title">Your prompt and response</h2>
                  <p>Paste an answer from any AI model.</p>
                </div>
                <span className="free-label">Free local checks</span>
              </div>
              <form onSubmit={(event) => void evaluate(event)}>
                <label htmlFor="prompt">What did you ask?</label>
                <textarea
                  id="prompt"
                  required
                  maxLength={20000}
                  rows={3}
                  value={input.prompt}
                  onChange={(e) => change("prompt", e.target.value)}
                  placeholder="Paste the prompt or instructions you gave the AI."
                />
                <label htmlFor="response">What did the AI answer?</label>
                <textarea
                  className="answer-input"
                  id="response"
                  required
                  maxLength={40000}
                  rows={7}
                  value={input.response}
                  onChange={(e) => change("response", e.target.value)}
                  placeholder="Paste the AI response you want to evaluate."
                />
                <label htmlFor="reference">
                  Reference answer <span>Optional</span>
                </label>
                <textarea
                  id="reference"
                  maxLength={20000}
                  rows={3}
                  value={input.reference}
                  onChange={(e) => change("reference", e.target.value)}
                  placeholder="Add an answer you trust, if you have one."
                />
                <p className="field-note">
                  Local checks compare wording. AI review can help compare
                  meaning.
                </p>
                <details className="requirements">
                  <summary>
                    Add specific requirements <span>Optional</span>
                  </summary>
                  <div className="requirements-grid">
                    <div>
                      <label htmlFor="required">Text it should include</label>
                      <textarea
                        id="required"
                        rows={3}
                        value={required}
                        onChange={(e) => {
                          setRequired(e.target.value);
                          setResult(null);
                        }}
                        placeholder="One word or phrase per line"
                      />
                    </div>
                    <div>
                      <label htmlFor="forbidden">Text it should avoid</label>
                      <textarea
                        id="forbidden"
                        rows={3}
                        value={forbidden}
                        onChange={(e) => {
                          setForbidden(e.target.value);
                          setResult(null);
                        }}
                        placeholder="One word or phrase per line"
                      />
                    </div>
                    <div>
                      <label htmlFor="format">Answer format</label>
                      <select
                        id="format"
                        value={input.output_format}
                        onChange={(e) =>
                          change(
                            "output_format",
                            e.target.value as "text" | "json",
                          )
                        }
                      >
                        <option value="text">Any text</option>
                        <option value="json">Valid JSON</option>
                      </select>
                    </div>
                    <div>
                      <label htmlFor="max-words">Maximum words</label>
                      <input
                        id="max-words"
                        type="number"
                        min="1"
                        max="20000"
                        placeholder="No limit"
                        value={input.max_words ?? ""}
                        onChange={(e) =>
                          change(
                            "max_words",
                            e.target.value ? Number(e.target.value) : null,
                          )
                        }
                      />
                    </div>
                  </div>
                </details>
                <div className="form-actions">
                  <button
                    type="submit"
                    className="primary"
                    disabled={
                      busy || !input.prompt.trim() || !input.response.trim()
                    }
                  >
                    {busy ? "Evaluating…" : "Evaluate response"}
                  </button>
                  <button
                    type="button"
                    className="subtle"
                    disabled={busy}
                    onClick={() => {
                      load(blank);
                      setResult(null);
                    }}
                  >
                    Clear
                  </button>
                </div>
                <p className="privacy-note">
                  Local checks are saved on this computer. AI review is optional
                  and requires your approval.
                </p>
              </form>
            </section>
            <Results
              result={result}
              onUpdate={(updated) =>
                setResult((current) =>
                  current?.id === updated.id ? updated : current,
                )
              }
            />
          </div>
        ) : (
          <section className="saved-list" aria-label="Evaluation history">
            {!history.length ? (
              <div className="empty">
                <h2>No evaluations yet.</h2>
                <p>Evaluate a response and it will appear here.</p>
                <button onClick={() => setTab("evaluate")}>
                  Evaluate a response
                </button>
              </div>
            ) : (
              history.map((item) => (
                <article key={item.id}>
                  <button
                    className="saved-item"
                    onClick={() =>
                      void act(async () => {
                        const saved = await api<Evaluation>(
                          `/evaluations/${item.id}`,
                        );
                        load(saved.input);
                        setResult(saved);
                        setTab("evaluate");
                      })
                    }
                  >
                    <strong>{item.prompt}</strong>
                    <span>
                      {item.summary.passed}/{item.summary.checked} checks passed
                      · {new Date(item.created_at).toLocaleString()}
                    </span>
                  </button>
                  <button
                    className="delete"
                    aria-label={`Delete evaluation: ${item.prompt}`}
                    onClick={() =>
                      void act(async () => {
                        await api<void>(
                          `/evaluations/${item.id}`,
                          undefined,
                          "DELETE",
                        );
                        setHistory(
                          await api<SavedEvaluation[]>("/evaluations"),
                        );
                        if (result?.id === item.id) setResult(null);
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
          AI Eval checks answers, not model speed. AI feedback can be wrong;
          review important conclusions yourself.
        </footer>
      </main>
    </div>
  );
}
