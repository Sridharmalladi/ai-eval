export type Model = {
  id: string;
  name: string;
  can_judge: boolean;
  pricing: { prompt: string; completion: string };
};
export type Dimension = { id: string; name: string; description: string };
export type Rubric = {
  id: string;
  name: string;
  criteria: Dimension[];
  limitation: string;
};
export type PracticeQuestion = {
  id: string;
  name: string;
  category: string;
  prompt: string;
  reference: string;
};
export type RequestInput = {
  mode: "generate" | "paste";
  prompt: string;
  response: string;
  reference: string;
  source_models: string[];
  judge_model: string;
  budget_usd: number;
  example_id: string | null;
  practice_set: boolean;
};
export type Plan = {
  id: string;
  model_calls: number;
  answers: number;
  reserved_usd: number;
  notice: string;
  request: RequestInput;
};
export type Grade = {
  summary: string;
  criteria: {
    criterion: string;
    score: number | null;
    reason: string;
    evidence: string;
  }[];
  suggestions: string[];
  correctness_basis: string;
  aggregate: {
    score: number | null;
    out_of: number;
    assessed: number;
    total: number;
  };
};
export type Answer = {
  id: string;
  question: { id: string; name: string; prompt: string; reference: string };
  source_model: string;
  answer: string;
  status: string;
  error: string | null;
  grade: Grade | null;
  generation: {
    actual_model: string;
    provider: string | null;
    truncated: boolean;
  } | null;
  review: { actual_model: string; provider: string | null } | null;
};
export type Run = {
  id: string;
  created_at: string;
  status: string;
  request: RequestInput;
  rubric: Rubric;
  judge_model: string;
  answers: Answer[];
  notice: string;
  cost: {
    budget_usd: number;
    reserved_usd: number;
    recorded_usd: number;
    complete: boolean;
    accounted_usd?: number;
  };
};
export type SavedRun = {
  id: string;
  created_at: string;
  status: string;
  prompt: string;
  judge_model: string;
  completed: number;
  total: number;
};
export const running = (run: Run | null) =>
  !!run && ["queued", "running"].includes(run.status);
export const usd = (value: number) =>
  "$" +
  (value === 0 ? "0" : value < 0.01 ? value.toFixed(6) : value.toFixed(4));
