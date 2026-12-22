import { useState } from "react";
import { running, usd } from "./types";
import type { Run, Answer } from "./types";

const displayModel = (id: string) =>
  id === "pasted-answer" ? "Pasted answer" : id;
function average(rows: Answer[], criterion?: string) {
  const values = rows.flatMap((row) => {
    const value = criterion
      ? row.grade?.criteria.find((c) => c.criterion === criterion)?.score
      : row.grade?.aggregate.score;
    return value === null || value === undefined ? [] : [value];
  });
  return {
    value: values.length
      ? (values.reduce((a, b) => a + b, 0) / values.length).toFixed(2)
      : "—",
    count: values.length,
  };
}
export function RunResults({
  run,
  onCancel,
}: {
  run: Run | null;
  onCancel: () => void;
}) {
  const [question, setQuestion] = useState("");
  if (!run)
    return (
      <section className="empty-results">
        <h2>Scored answers, without writing a rubric</h2>
        <p>
          Ask a question and choose models. AI Eval generates the answers,
          applies the built-in five-part rubric, and explains each score.
        </p>
        <p className="quiet">
          Prefer to evaluate an existing answer? Switch to “Paste an answer.”
        </p>
      </section>
    );
  const questions = [
    ...new Map(run.answers.map((a) => [a.question.id, a.question])).values(),
  ];
  const selected = questions.some((q) => q.id === question)
    ? question
    : questions[0]?.id;
  const visible = run.answers.filter((a) => a.question.id === selected);
  const groups = [...new Set(run.answers.map((a) => a.source_model))];
  const completed = run.answers.filter((a) => a.status === "completed").length;
  return (
    <section className="evaluation-results" aria-label="Evaluation results">
      <div className="section-heading">
        <div>
          <h2>Evaluation results</h2>
          <p role="status">
            {running(run)
              ? `Evaluating answers: ${completed} of ${run.answers.length} complete`
              : `${completed} of ${run.answers.length} answers evaluated · ${run.status}`}
          </p>
        </div>
        <div className="result-actions">
          {running(run) && <button onClick={onCancel}>Stop new calls</button>}
          <a className="text-link" href={`/api/runs/${run.id}/export`}>
            Export results
          </a>
        </div>
      </div>
      <p className="scope-note">{run.notice}</p>
      <div className="table-scroll">
        <table>
          <caption>
            Same rubric and reviewer for every model. Scores are AI judgments,
            not official benchmark rankings.
          </caption>
          <thead>
            <tr>
              <th>Quality criterion</th>
              {groups.map((model) => (
                <th key={model}>{displayModel(model)}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {run.rubric.criteria.map((c) => (
              <tr key={c.id}>
                <th scope="row">{c.name}</th>
                {groups.map((model) => {
                  const score = average(
                    run.answers.filter((a) => a.source_model === model),
                    c.id,
                  );
                  return (
                    <td key={model}>
                      {score.value === "—"
                        ? "Not assessed"
                        : `${score.value} / 4`}
                      <small>{score.count} assessed</small>
                    </td>
                  );
                })}
              </tr>
            ))}
            <tr className="overall">
              <th scope="row">Overall judgment</th>
              {groups.map((model) => {
                const rows = run.answers.filter(
                  (a) => a.source_model === model,
                );
                const score = average(rows);
                return (
                  <td key={model}>
                    {score.value === "—" ? "Not scored" : `${score.value} / 4`}
                    <small>
                      {score.count}/{rows.length} answers scored
                    </small>
                  </td>
                );
              })}
            </tr>
          </tbody>
        </table>
      </div>
      <p className="quiet">
        Unassessed dimensions and failed requests are excluded, not treated as
        zero. Compare scores alongside coverage. Correctness without a reference
        is judged from model knowledge, not independent fact-checking.
      </p>
      {questions.length > 1 && (
        <>
          <label htmlFor="result-question">Inspect a practice question</label>
          <select
            id="result-question"
            value={selected}
            onChange={(e) => setQuestion(e.target.value)}
          >
            {questions.map((q) => (
              <option key={q.id} value={q.id}>
                {q.name}
              </option>
            ))}
          </select>
        </>
      )}
      <div className={`answer-grid ${visible.length > 1 ? "comparison" : ""}`}>
        {visible.map((a) => (
          <article className="answer-card" key={a.id}>
            <div className="answer-heading">
              <h3>{displayModel(a.source_model)}</h3>
              <span className={`status ${a.status}`}>{a.status}</span>
            </div>
            <p className="question-text">{a.question.prompt}</p>
            {a.answer ? (
              <>
                <h4>Model answer</h4>
                <p className="answer-text">{a.answer}</p>
              </>
            ) : (
              <p className="quiet">
                {a.status === "error"
                  ? "No answer was returned."
                  : "Waiting for the model…"}
              </p>
            )}
            {a.generation?.truncated && (
              <p className="error">
                This answer reached the output token limit and may be
                incomplete.
              </p>
            )}
            {a.error && (
              <p role="alert" className="error">
                {a.error}
              </p>
            )}
            {a.grade && (
              <>
                <div className="grade-summary">
                  <strong>
                    {a.grade.aggregate.score === null
                      ? "Not scored"
                      : `${a.grade.aggregate.score} / 4`}
                  </strong>
                  <span>
                    {a.grade.aggregate.assessed}/5 dimensions assessed
                  </span>
                  <p>{a.grade.summary}</p>
                </div>
                <div className="dimension-results">
                  {a.grade.criteria.map((c) => (
                    <details key={c.criterion}>
                      <summary>
                        {
                          run.rubric.criteria.find((r) => r.id === c.criterion)
                            ?.name
                        }
                        <span>
                          {c.score === null ? "Not assessed" : `${c.score} / 4`}
                        </span>
                      </summary>
                      <p>{c.reason}</p>
                      {c.evidence && <blockquote>{c.evidence}</blockquote>}
                    </details>
                  ))}
                </div>
                {a.grade.suggestions.length > 0 && (
                  <>
                    <h4>How to improve</h4>
                    <ul>
                      {a.grade.suggestions.map((s, i) => (
                        <li key={i}>{s}</li>
                      ))}
                    </ul>
                  </>
                )}
                <p className="quiet">{a.grade.correctness_basis}</p>
              </>
            )}
            <details className="metadata">
              <summary>Reference and model details</summary>
              <p>
                Reference: {a.question.reference || "No reference supplied"}
              </p>
              <p>Requested reviewer: {run.judge_model}</p>
              <p>
                Actual reviewer: {a.review?.actual_model || "Not returned"}
                {a.review?.provider ? ` (${a.review.provider})` : ""}
              </p>
              <p>
                Actual answer model:{" "}
                {a.generation?.actual_model || displayModel(a.source_model)}
              </p>
              <p>Rubric: {run.rubric.id}</p>
            </details>
          </article>
        ))}
      </div>
      <p className="quiet">
        Recorded inference cost: {usd(run.cost.recorded_usd)}
        {run.cost.complete
          ? ""
          : " plus unknown billing; the conservative reservation is retained"}
        . Approved budget: {usd(run.cost.budget_usd)}.
      </p>
    </section>
  );
}
