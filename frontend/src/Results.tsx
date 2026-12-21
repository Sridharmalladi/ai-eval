import type { Evaluation } from "./types";
import { Reviewer } from "./Reviewer";

const labels = {
  pass: "Passed",
  fail: "Needs attention",
  review: "Review wording",
  not_checked: "Not checked",
};
export function Results({
  result,
  onUpdate,
}: {
  result: Evaluation | null;
  onUpdate: (r: Evaluation) => void;
}) {
  if (!result)
    return (
      <section className="results empty" aria-labelledby="results-title">
        <div className="paper-symbol" aria-hidden="true">
          ✓
        </div>
        <h2 id="results-title">Results will appear here</h2>
        <p>
          Evaluate a response to see which requirements it meets, what needs
          attention, and what still needs a human review.
        </p>
        <p className="quiet">
          Your results will appear here. Nothing is sent to an AI provider
          during local checks.
        </p>
      </section>
    );
  const { summary } = result;
  return (
    <section className="results" aria-labelledby="results-title">
      <div className="section-heading">
        <div>
          <h2 id="results-title">Evaluation results</h2>
          <p>Checks against your requirements</p>
        </div>
        <a className="text-link" href={`/api/evaluations/${result.id}/export`}>
          Export
        </a>
      </div>
      <div className="summary" role="status">
        <strong>
          {summary.checked
            ? `${summary.passed} of ${summary.checked} checks passed`
            : "No quality requirements selected"}
        </strong>
        <span>
          {summary.failed
            ? `${summary.failed} need attention`
            : summary.checked
              ? "No failed text checks"
              : "Add requirements or request an AI review below"}
          {summary.needs_review
            ? ` · ${summary.needs_review} needs review`
            : ""}
        </span>
      </div>
      <p className="scope-note">
        These checks verify text and format. They do not prove that an answer is
        factually correct.
      </p>
      <div className="check-list">
        {result.checks.map((check) => (
          <article className={`check ${check.status}`} key={check.id}>
            <div className="check-top">
              <h3>{check.title}</h3>
              <span className="status">{labels[check.status]}</span>
            </div>
            <p>{check.reason}</p>
            {check.evidence && <blockquote>{check.evidence}</blockquote>}
          </article>
        ))}
      </div>
      <Reviewer key={result.id} result={result} onUpdate={onUpdate} />
    </section>
  );
}
