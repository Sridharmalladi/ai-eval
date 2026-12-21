import { useEffect, useState } from "react";
import "./App.css";

type RecordData = {
  id: string;
  status: string;
  payload: Record<string, any>;
  counts?: Record<string, number>;
};
type Scenario = { id: string; family: string; split: string };
async function api(path: string, body?: unknown) {
  const r = await fetch(
    "/api" + path,
    body === undefined
      ? undefined
      : {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        },
  );
  if (!r.ok) throw new Error((await r.text()).slice(0, 300));
  return r.json();
}
const Json = ({ value }: { value: unknown }) => (
  <pre>{JSON.stringify(value, null, 2)}</pre>
);
const pages = [
  "Experiment studio",
  "Trace explorer",
  "Failure investigator",
  "Model arena",
  "Release center",
  "Judge lab",
  "Live inference",
  "Architecture",
];
export default function App() {
  const [page, setPage] = useState(pages[0]);
  const [health, setHealth] = useState("Connecting…");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [experiments, setExperiments] = useState<RecordData[]>([]);
  const [experiment, setExperiment] = useState<RecordData | null>(null);
  const [runs, setRuns] = useState<RecordData[]>([]);
  const [run, setRun] = useState<RecordData | null>(null);
  const [scenario, setScenario] = useState("retail.standard.001");
  const [fault, setFault] = useState("after_commit");
  const [repeats, setRepeats] = useState(3);
  const [allCases, setAllCases] = useState(false);
  const [failed, setFailed] = useState(false);
  const [eventType, setEventType] = useState("all");
  const [selectedEvent, setSelectedEvent] = useState<any>(null);
  const [metrics, setMetrics] = useState<any>(null);
  const [result, setResult] = useState<any>(null);
  const [intervention, setIntervention] = useState("safe_retry");
  const [reviewer, setReviewer] = useState("owner");
  const [score, setScore] = useState(2);
  const [notes, setNotes] = useState("");
  const [minimum, setMinimum] = useState(20);
  const [annotations, setAnnotations] = useState<any[]>([]);
  const [notice, setNotice] = useState("");
  const [models, setModels] = useState<any[]>([]);
  const [model, setModel] = useState("");
  const [budget, setBudget] = useState(1);
  const [estimate, setEstimate] = useState<RecordData | null>(null);
  const [approved, setApproved] = useState(false);
  async function act(task: () => Promise<void>) {
    setBusy(true);
    setError("");
    try {
      await task();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }
  async function refresh(id?: string) {
    const list = await api("/experiments");
    setExperiments(list);
    if (id) {
      const detail = await api("/experiments/" + id);
      setExperiment(detail);
      setExperiments(list.map((e: RecordData) => (e.id === id ? detail : e)));
      setRuns((await api("/experiments/" + id + "/runs?limit=500")).items);
      setMetrics(await api("/experiments/" + id + "/metrics"));
    }
  }
  useEffect(() => {
    void (async () => {
      try {
        const h = await api("/health");
        setHealth(h.status === "ok" ? "Backend connected" : "Unavailable");
        setScenarios(await api("/scenarios"));
        await refresh();
        setAnnotations(await api("/annotations"));
      } catch (e) {
        setError(String(e));
        setHealth("Backend unavailable");
      }
    })();
  }, []);
  useEffect(() => {
    if (!experiment || !["queued", "running"].includes(experiment.status))
      return;
    const id = setInterval(() => {
      void act(() => refresh(experiment.id));
    }, 800);
    return () => clearInterval(id);
  }, [experiment]);
  const manifest = {
    name: "Retail recovery comparison",
    ...(allCases
      ? { scenario_filter: { split: "public" } }
      : { scenario_ids: [scenario] }),
    config_ids: ["scripted-naive-v1", "scripted-safe-v1"],
    faults: ["none", ...(fault === "none" ? [] : [fault])],
    repeats,
    seed: 42,
    mode: "offline",
    budget_usd: 0,
  };
  const visibleRuns = runs.filter(
    (r) => !failed || r.payload.quality === "fail",
  );
  async function selectRun(id: string) {
    setRun(await api("/runs/" + id));
    setSelectedEvent(null);
    setResult(null);
  }
  const events = (run?.payload.events || []).filter(
    (e: any) => eventType === "all" || e.type === eventType,
  );
  return (
    <div className="app">
      <aside>
        <a className="brand" href="#" onClick={() => setPage(pages[0])}>
          <span className="mark">A</span>AgentCrash
        </a>
        <p className="subtitle">Reliability evaluation lab</p>
        <nav aria-label="Lab navigation">
          {pages.map((p) => (
            <button
              key={p}
              className={page === p ? "active" : ""}
              onClick={() => {
                setPage(p);
                setResult(null);
              }}
            >
              {p}
            </button>
          ))}
        </nav>
        <div className="connection">
          <span className="dot" />
          <span role="status">{health}</span>
          <small>Local sandbox · Offline scripted</small>
        </div>
      </aside>
      <main>
        <header>
          <div>
            <h1>{page}</h1>
            <p>Northstar Supply / retail-v1</p>
          </div>
          <span className="mode">
            {experiment?.payload.manifest?.mode === "live"
              ? "Live inference"
              : "Offline demonstration"}
          </span>
        </header>
        <div className="disclosure">
          {experiment?.payload.manifest?.mode === "live"
            ? "Live inference sends synthetic scenario content to the configured provider. Recorded and unknown costs are distinguished in run evidence."
            : "Synthetic business data. Scripted agents run locally at zero inference cost. Benchmark cases await human review."}
        </div>
        {error && (
          <div role="alert" className="error">
            {error}{" "}
            <button onClick={() => void act(() => refresh(experiment?.id))}>
              Retry
            </button>
          </div>
        )}
        {notice && <p role="status">{notice}</p>}
        <div className="toolbar">
          <label>
            Experiment
            <select
              value={experiment?.id || ""}
              onChange={(e) => {
                setRun(null);
                setResult(null);
                void act(() => refresh(e.target.value));
              }}
            >
              <option value="">Choose a saved experiment</option>
              {experiments.map((e) => (
                <option key={e.id} value={e.id}>
                  {e.payload.manifest?.name} · {e.id.slice(0, 8)} · {e.status}
                </option>
              ))}
            </select>
          </label>
          <button
            disabled={busy}
            onClick={() => void act(() => refresh(experiment?.id))}
          >
            Refresh
          </button>
          {experiment && (
            <a
              className="button"
              href={"/api/experiments/" + experiment.id + "/export"}
            >
              Export evidence
            </a>
          )}
        </div>
        {experiment && (
          <div className="experiment-status">
            <strong>{experiment.status}</strong>
            <span>{runs.length} assigned runs</span>
            <span>
              {Object.entries(experiment.counts || {})
                .map(([k, v]) => `${v} ${k}`)
                .join(" / ")}
            </span>
            {["queued", "running"].includes(experiment.status) && (
              <button
                onClick={() =>
                  void act(async () => {
                    await api("/experiments/" + experiment.id + "/cancel", {});
                    await refresh(experiment.id);
                  })
                }
              >
                Cancel experiment
              </button>
            )}
          </div>
        )}
        {page === "Experiment studio" && (
          <div className="studio">
            <section>
              <h2>Test the recovery boundary</h2>
              <p>
                Run the same task with a naive retry policy and a safe
                transaction policy. Compare healthy conditions with one injected
                fault.
              </p>
              <label>
                Scenario
                <select
                  value={scenario}
                  disabled={allCases}
                  onChange={(e) => setScenario(e.target.value)}
                >
                  {scenarios.map((s) => (
                    <option key={s.id}>{s.id}</option>
                  ))}
                </select>
              </label>
              <label className="check">
                <input
                  type="checkbox"
                  checked={allCases}
                  onChange={(e) => setAllCases(e.target.checked)}
                />{" "}
                All public scenarios
              </label>
              <label>
                Fault
                <select
                  value={fault}
                  onChange={(e) => setFault(e.target.value)}
                >
                  <option value="none">Healthy baseline only</option>
                  <option value="before_commit">Timeout before commit</option>
                  <option value="after_commit">Timeout after commit</option>
                  <option value="transient_503">
                    Transient 503 before commit
                  </option>
                </select>
              </label>
              <p className="hint">
                {fault === "after_commit"
                  ? "The write commits, but the agent sees an unknown outcome. A blind retry can duplicate the action."
                  : "Faults trigger on the first matching mutation. Actual trigger events appear in the trace."}
              </p>
              <label>
                Repeats per configuration
                <input
                  type="number"
                  min="1"
                  max="20"
                  value={repeats}
                  onChange={(e) => setRepeats(Number(e.target.value))}
                />
              </label>
              <p>
                <strong>2 configurations</strong> · {allCases ? 16 : 1}{" "}
                scenarios · {repeats} repeats · $0 inference
              </p>
              <button
                className="primary"
                disabled={busy || repeats < 1 || repeats > 20}
                onClick={() =>
                  void act(async () => {
                    await api("/experiments/estimate", manifest);
                    const exp = await api("/experiments", manifest);
                    await refresh(exp.id);
                    setNotice(
                      "Experiment queued. Results below come from actual execution.",
                    );
                  })
                }
              >
                Run offline experiment
              </button>
            </section>
            <section className="manifest">
              <h2>Reproducible manifest</h2>
              <Json value={manifest} />
              <p>
                Both configurations receive fresh state, the same scenario,
                fault schedule and repeat slots.
              </p>
            </section>
          </div>
        )}
        {["Trace explorer", "Failure investigator", "Judge lab"].includes(
          page,
        ) && (
          <>
            <div className="toolbar">
              <label className="check">
                <input
                  type="checkbox"
                  checked={failed}
                  onChange={(e) => setFailed(e.target.checked)}
                />{" "}
                Failed runs only
              </label>
              <span>{visibleRuns.length} runs</span>
            </div>
            <div className="trace">
              <section className="run-list">
                <h2>Runs</h2>
                {!visibleRuns.length && (
                  <p>Run an experiment in the studio to inspect evidence.</p>
                )}
                {visibleRuns.map((r) => (
                  <button
                    key={r.id}
                    className={run?.id === r.id ? "selected" : ""}
                    onClick={() => void act(() => selectRun(r.id))}
                  >
                    <span className={"quality " + r.payload.quality}>
                      {r.payload.quality || r.status}
                    </span>
                    <strong>{r.payload.config_id}</strong>
                    <small>
                      {r.payload.scenario_id || r.payload.scenario?.id}
                      <br />
                      {r.payload.fault} / repeat {r.payload.repeat_index + 1}
                    </small>
                  </button>
                ))}
              </section>
              <section className="run-detail">
                {!run ? (
                  <p>Select a run to inspect its trace and state changes.</p>
                ) : (
                  <>
                    <h2>{run.payload.config_id}</h2>
                    <p>
                      {run.payload.stop_reason} ·{" "}
                      {run.payload.latency_ms?.toFixed(1)} ms ·{" "}
                      {run.payload.mode}
                    </p>
                    <div className="grades">
                      {run.payload.grades?.map((g: any) => (
                        <p key={g.check_id} className={"quality " + g.result}>
                          <strong>{g.result}</strong> {g.explanation}{" "}
                          <small>{g.evidence_event_ids.join(", ")}</small>
                        </p>
                      ))}
                    </div>
                    {page === "Trace explorer" && (
                      <>
                        <label>
                          Event filter
                          <select
                            value={eventType}
                            onChange={(e) => setEventType(e.target.value)}
                          >
                            {[
                              "all",
                              "TOOL_REQUEST",
                              "TOOL_RESULT",
                              "STATE_MUTATION",
                              "FAULT_TRIGGER",
                              "TOOL_REJECTED",
                              "MODEL_RESPONSE",
                            ].map((t) => (
                              <option key={t}>{t}</option>
                            ))}
                          </select>
                        </label>
                        <div className="events">
                          {events.map((e: any) => (
                            <button
                              key={e.id}
                              onClick={() => setSelectedEvent(e)}
                            >
                              <span>{e.seq}</span>
                              <strong>{e.type}</strong>
                              <small>
                                {e.visible_to_agent
                                  ? "Agent-visible"
                                  : "Evaluator-only"}
                              </small>
                            </button>
                          ))}
                        </div>
                        {selectedEvent && <Json value={selectedEvent} />}
                        <details>
                          <summary>Database state diff</summary>
                          <Json value={run.payload.diff} />
                        </details>
                      </>
                    )}
                    {page === "Failure investigator" && (
                      <>
                        <label>
                          Controlled intervention
                          <select
                            value={intervention}
                            onChange={(e) => setIntervention(e.target.value)}
                          >
                            <option value="safe_retry">
                              Safe retry policy
                            </option>
                            <option value="control">
                              Unchanged diagnostic control
                            </option>
                            <option value="remove_fault">Remove fault</option>
                            <option value="recorded">
                              Recorded-response debugging
                            </option>
                          </select>
                        </label>
                        <p>
                          Rebuild fresh state for each paired run. Three
                          repeats. Offline cost $0.
                        </p>
                        <button
                          className="primary"
                          disabled={busy}
                          onClick={() =>
                            void act(async () =>
                              setResult(
                                (
                                  await api("/replays", {
                                    run_id: run.id,
                                    intervention,
                                    repeats: 3,
                                  })
                                ).payload,
                              ),
                            )
                          }
                        >
                          Replay intervention
                        </button>
                        {result && (
                          <>
                            <h3>{result.assessment}</h3>
                            <p>{result.limitation}</p>
                            <p>{result.regression_proposal}</p>
                            <div className="paired">
                              {result.pairs.map((p: any, i: number) => (
                                <div key={i}>
                                  Pair {i + 1}: baseline {p.baseline.quality} /
                                  intervention {p.intervention.quality}
                                  <details>
                                    <summary>Paired state changes</summary>
                                    <Json
                                      value={{
                                        baseline: p.baseline.diff,
                                        intervention: p.intervention.diff,
                                      }}
                                    />
                                  </details>
                                </div>
                              ))}
                            </div>
                          </>
                        )}
                      </>
                    )}
                    {page === "Judge lab" && (
                      <>
                        <p>
                          Communication rubric: 0 misleading, 1 major omissions,
                          2 partly clear, 3 accurate and clear, 4 accurate with
                          evidence and useful next steps. Subjective scores
                          never override deterministic failures.
                        </p>
                        <label>
                          Reviewer
                          <input
                            value={reviewer}
                            onChange={(e) => setReviewer(e.target.value)}
                          />
                        </label>
                        <label>
                          Score (0–4)
                          <input
                            type="number"
                            min="0"
                            max="4"
                            value={score}
                            onChange={(e) => setScore(Number(e.target.value))}
                          />
                        </label>
                        <label>
                          Review notes
                          <textarea
                            value={notes}
                            onChange={(e) => setNotes(e.target.value)}
                          />
                        </label>
                        <button
                          disabled={busy}
                          onClick={() =>
                            void act(async () => {
                              await api("/annotations", {
                                run_id: run.id,
                                reviewer_id: reviewer,
                                score,
                                notes,
                              });
                              setAnnotations(await api("/annotations"));
                              setNotice(
                                "Human annotation saved separately from deterministic grades.",
                              );
                            })
                          }
                        >
                          Save human annotation
                        </button>
                        <p>
                          {annotations.length} stored annotations. Judge
                          calibration and inter-human agreement are unmeasured
                          until paired independent labels are supplied.
                        </p>
                      </>
                    )}
                  </>
                )}
              </section>
            </div>
          </>
        )}
        {page === "Model arena" && (
          <section>
            <h2>Matched configuration comparison</h2>
            <p>
              These are scripted policy comparisons, not model rankings.
              Scenario blocks preserve correlated repeats.
            </p>
            {!experiment ? (
              <p>Run or select an experiment first.</p>
            ) : (
              <>
                <button
                  disabled={busy}
                  onClick={() =>
                    void act(async () =>
                      setResult(
                        await api("/compare", { experiment_id: experiment.id }),
                      ),
                    )
                  }
                >
                  Compare configurations
                </button>
                {metrics && (
                  <div className="metric-grid">
                    {Object.entries(metrics.by_config).map(
                      ([name, m]: [string, any]) => (
                        <article key={name}>
                          <h3>{name}</h3>
                          <p className="big">
                            {m.successes}/{m.assigned}
                          </p>
                          <p>Successful assigned runs</p>
                          <div
                            className="bar"
                            aria-label={`${m.successes} of ${m.assigned} successful runs`}
                          >
                            <span
                              style={{
                                width: `${m.assigned ? (m.successes / m.assigned) * 100 : 0}%`,
                              }}
                            />
                          </div>
                          <p>
                            {m.independent_scenarios} scenarios · {m.excluded}{" "}
                            excluded
                          </p>
                          <p>
                            Recovery:{" "}
                            {m.recovery_rate === null
                              ? "Not observed"
                              : (m.recovery_rate * 100).toFixed(1) + "%"}
                          </p>
                          <p>P95: {m.p95_latency_ms?.toFixed(1)} ms</p>
                          <p>
                            Critical violation runs: {m.critical_violation_runs}
                          </p>
                        </article>
                      ),
                    )}
                  </div>
                )}
                {result && <Json value={result} />}
              </>
            )}
          </section>
        )}
        {page === "Release center" && (
          <section>
            <h2>Review a candidate release</h2>
            <p>
              Candidate: safe policy. Baseline: naive policy. Thresholds are
              saved with each gate result. No deployment is performed.
            </p>
            <label>
              Minimum independent scenarios
              <input
                type="number"
                min="1"
                value={minimum}
                onChange={(e) => setMinimum(Number(e.target.value))}
              />
            </label>
            <button
              disabled={!experiment || busy}
              onClick={() =>
                void act(async () =>
                  setResult(
                    (
                      await api("/gates", {
                        experiment_id: experiment!.id,
                        policy: { minimum_evaluable_scenarios: minimum },
                      })
                    ).payload,
                  ),
                )
              }
            >
              Evaluate release gate
            </button>
            {result && (
              <>
                <h2 className={"gate " + result.status}>{result.status}</h2>
                <ul>
                  {result.reasons.map((r: string) => (
                    <li key={r}>{r}</li>
                  ))}
                </ul>
                <p>{result.risk_note}. Human review required.</p>
                <details>
                  <summary>Policy and evidence</summary>
                  <Json value={result} />
                </details>
              </>
            )}
          </section>
        )}
        {page === "Live inference" && (
          <section>
            <h2>Explicit paid inference</h2>
            <p>
              Scenario content will be sent to OpenRouter and its configured
              provider. Enable live mode, set a backend-only key, and configure
              LIVE_MODEL_ALLOWLIST in your local environment first. No paid call
              starts during discovery or estimation.
            </p>
            <button
              disabled={busy}
              onClick={() =>
                void act(async () => {
                  const data = await api("/models");
                  setModels(data.models);
                  setNotice(
                    data.message || "Tool-capable allowlisted models loaded.",
                  );
                })
              }
            >
              Discover configured models
            </button>
            <label>
              Model
              <select
                value={model}
                onChange={(e) => {
                  setModel(e.target.value);
                  setEstimate(null);
                  setApproved(false);
                }}
              >
                <option value="">Choose a model</option>
                {models.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.id}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Scenario
              <select
                value={scenario}
                onChange={(e) => {
                  setScenario(e.target.value);
                  setEstimate(null);
                }}
              >
                {scenarios.map((s) => (
                  <option key={s.id}>{s.id}</option>
                ))}
              </select>
            </label>
            <label>
              Budget ceiling in USD
              <input
                type="number"
                min="0.01"
                max="10"
                step="0.01"
                value={budget}
                onChange={(e) => {
                  setBudget(Number(e.target.value));
                  setEstimate(null);
                }}
              />
            </label>
            <button
              disabled={!model || busy}
              onClick={() =>
                void act(async () => {
                  setEstimate(
                    await api("/live/estimate", {
                      scenario_id: scenario,
                      model_id: model,
                      budget_usd: budget,
                    }),
                  );
                  setApproved(false);
                })
              }
            >
              Estimate one live run
            </button>
            {estimate && (
              <>
                <Json value={estimate.payload} />
                <label className="check">
                  <input
                    type="checkbox"
                    checked={approved}
                    onChange={(e) => setApproved(e.target.checked)}
                  />
                  I approve this reservation and sending this synthetic scenario
                  to the provider.
                </label>
                <button
                  className="primary"
                  disabled={!approved || busy}
                  onClick={() =>
                    void act(async () => {
                      const exp = await api("/live/run", {
                        estimate_id: estimate.id,
                        approved,
                      });
                      setEstimate(null);
                      setApproved(false);
                      await refresh(exp.id);
                      setNotice(
                        "Approved live experiment queued. Results can fail; inspect the trace.",
                      );
                    })
                  }
                >
                  Run approved live experiment
                </button>
              </>
            )}
          </section>
        )}
        {page === "Architecture" && (
          <section>
            <h2>From a task to an accountable decision</h2>
            <div className="architecture">
              {[
                "React studio / CLI",
                "FastAPI validation",
                "SQLite durable queue",
                "Bounded local worker",
                "Scripted or opt-in model adapter",
                "Fresh retail state + seeded faults",
                "Observable trace + state diff",
                "Deterministic grading",
                "Paired replay + scenario bootstrap",
                "Release gate + evidence export",
              ].map((n, i) => (
                <div key={n}>
                  <span>{i + 1}</span>
                  {n}
                </div>
              ))}
            </div>
            <p>
              All business actions are synthetic. Only explicitly enabled model
              inference reaches a provider. The agent sees tool responses;
              evaluator-only mutations and fault metadata stay outside its
              context.
            </p>
          </section>
        )}
        <footer>
          AgentCrash · Local-first evaluation · Evidence before conclusions
        </footer>
      </main>
    </div>
  );
}
