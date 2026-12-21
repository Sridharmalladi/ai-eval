import { useState } from "react";
import { api } from "./api";
import type { Evaluation } from "./types";

type Estimate = { id: string; reserved_usd: number; notice: string };
const names: Record<string, string> = {
  relevance: "Relevance",
  instructions: "Following instructions",
  clarity: "Clarity",
  reference_alignment: "Alignment with reference",
};
export function Reviewer({
  result,
  onUpdate,
}: {
  result: Evaluation;
  onUpdate: (r: Evaluation) => void;
}) {
  const [models, setModels] = useState<{ id: string }[]>([]);
  const [model, setModel] = useState("");
  const [notice, setNotice] = useState("");
  const [estimate, setEstimate] = useState<Estimate | null>(null);
  const [approved, setApproved] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function run(task: () => Promise<void>) {
    setBusy(true);
    setError("");
    try {
      await task();
    } catch (e) {
      setError(
        e instanceof Error
          ? e.message
          : "AI review failed. Your local checks are still saved.",
      );
    } finally {
      setBusy(false);
    }
  }
  const feedback = result.ai_review;
  return (
    <details className="reviewer">
      <summary>
        Get an AI review <span>Optional</span>
      </summary>
      <p>
        A reviewer model can assess relevance, instructions, clarity, and
        alignment with your reference. This sends your text to an external
        provider and may cost money.
      </p>
      {feedback?.status === "completed" && feedback.feedback && (
        <div className="ai-feedback">
          <h3>AI feedback</h3>
          <p>{feedback.feedback.summary}</p>
          {feedback.feedback.criteria.map((c) => (
            <article key={c.criterion}>
              <h4>
                {names[c.criterion]}{" "}
                <span>
                  {c.score === null ? "Not assessed" : `${c.score}/4`}
                </span>
              </h4>
              <p>{c.reason}</p>
              {c.evidence && <blockquote>{c.evidence}</blockquote>}
            </article>
          ))}
          {feedback.feedback.suggestions.length > 0 && (
            <>
              <h4>Suggested improvements</h4>
              <ul>
                {feedback.feedback.suggestions.map((s, i) => (
                  <li key={i}>{s}</li>
                ))}
              </ul>
            </>
          )}
          <p className="quiet">
            Reviewer: {feedback.model}. {feedback.limitation}
          </p>
        </div>
      )}
      {feedback?.status === "error" && <p role="alert">{feedback.reason}</p>}
      <button
        type="button"
        disabled={busy}
        onClick={() =>
          void run(async () => {
            const data = await api<{
              enabled: boolean;
              models: { id: string }[];
            }>("/models");
            setModels(data.models);
            setNotice(
              !data.enabled
                ? "AI review is not configured. Add your OpenRouter key and allowed reviewer model in the backend .env file, then restart. Local checks are ready to use."
                : !data.models.length
                  ? "No configured reviewer models are available. Check LIVE_MODEL_ALLOWLIST in .env."
                  : "Choose a reviewer model below.",
            );
          })
        }
      >
        Load reviewer models
      </button>
      {notice && <p role="status">{notice}</p>}
      {models.length > 0 && (
        <>
          <label htmlFor="review-model">Reviewer model</label>
          <select
            id="review-model"
            value={model}
            onChange={(e) => {
              setModel(e.target.value);
              setEstimate(null);
              setApproved(false);
            }}
          >
            <option value="">Choose a model</option>
            {models.map((m) => (
              <option key={m.id}>{m.id}</option>
            ))}
          </select>
          <button
            type="button"
            disabled={!model || busy}
            onClick={() =>
              void run(async () => {
                setEstimate(
                  await api<Estimate>(
                    `/evaluations/${result.id}/review-estimate`,
                    { model_id: model, budget_usd: 0.25 },
                  ),
                );
                setApproved(false);
              })
            }
          >
            Estimate AI review
          </button>
        </>
      )}
      {estimate && (
        <div className="approval">
          <p>
            Estimated reservation:{" "}
            <strong>${estimate.reserved_usd.toFixed(4)}</strong>. Maximum
            approved budget: $0.25.
          </p>
          <p>{estimate.notice}</p>
          <label className="checkbox">
            <input
              type="checkbox"
              checked={approved}
              onChange={(e) => setApproved(e.target.checked)}
            />
            I approve this paid review and sending this text to the provider.
          </label>
          <button
            className="primary"
            type="button"
            disabled={!approved || busy}
            onClick={() =>
              void run(async () => {
                try {
                  onUpdate(
                    await api<Evaluation>(
                      `/evaluations/${result.id}/ai-review`,
                      { estimate_id: estimate.id, approved: true },
                    ),
                  );
                } finally {
                  setEstimate(null);
                  setApproved(false);
                }
              })
            }
          >
            {busy ? "Reviewing…" : "Run approved AI review"}
          </button>
        </div>
      )}
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
    </details>
  );
}
