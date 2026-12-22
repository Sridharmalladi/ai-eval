import { useState } from "react";
import type { Model } from "./types";

type Props = {
  models: Model[];
  judge: string;
  first: string;
  second: string;
  compare: boolean;
  mode: string;
  disabled: boolean;
  onJudge: (v: string) => void;
  onFirst: (v: string) => void;
  onSecond: (v: string) => void;
  onCompare: (v: boolean) => void;
};
export function ModelControls(p: Props) {
  const [search, setSearch] = useState("");
  const filtered = p.models.filter((m) =>
    (m.name + " " + m.id).toLowerCase().includes(search.toLowerCase()),
  );
  const options = (kind: "judge" | "first" | "second") => {
    const selected =
      kind === "judge" ? p.judge : kind === "first" ? p.first : p.second;
    return p.models.filter(
      (m) =>
        (filtered.includes(m) || m.id === selected) &&
        (kind === "judge" ? m.can_judge : m.id !== p.judge) &&
        (kind !== "second" || m.id !== p.first),
    );
  };
  return (
    <div className="model-controls">
      <label htmlFor="model-search">Find models</label>
      <input
        id="model-search"
        value={search}
        disabled={p.disabled}
        onChange={(e) => setSearch(e.target.value)}
        placeholder="Search by name or provider"
      />
      <div className="model-grid">
        {p.mode === "generate" && (
          <div>
            <label htmlFor="answer-model">Answer model</label>
            <select
              id="answer-model"
              value={p.first}
              disabled={p.disabled}
              onChange={(e) => p.onFirst(e.target.value)}
            >
              <option value="">Choose a model</option>
              {options("first").map((m) => (
                <option key={m.id} value={m.id}>
                  {m.name}
                </option>
              ))}
            </select>
          </div>
        )}
        <div>
          <label htmlFor="judge-model">Reviewer model</label>
          <select
            id="judge-model"
            value={p.judge}
            disabled={p.disabled}
            onChange={(e) => p.onJudge(e.target.value)}
          >
            <option value="">Choose a reviewer</option>
            {options("judge").map((m) => (
              <option key={m.id} value={m.id}>
                {m.name}
              </option>
            ))}
          </select>
        </div>
      </div>
      {p.mode === "generate" && (
        <>
          <label className="checkbox">
            <input
              type="checkbox"
              checked={p.compare}
              disabled={p.disabled}
              onChange={(e) => p.onCompare(e.target.checked)}
            />
            Compare with a second answer model
          </label>
          {p.compare && (
            <>
              <label htmlFor="second-model">Second answer model</label>
              <select
                id="second-model"
                value={p.second}
                disabled={p.disabled}
                onChange={(e) => p.onSecond(e.target.value)}
              >
                <option value="">Choose another model</option>
                {options("second").map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.name}
                  </option>
                ))}
              </select>
            </>
          )}
        </>
      )}
      <p className="field-note">
        The reviewer uses the same five criteria for every answer. Model names
        are hidden from it. Choose a different model family where possible.
      </p>
    </div>
  );
}
