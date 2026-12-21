export type EvaluationInput = {
  prompt: string;
  response: string;
  reference: string;
  required_phrases: string[];
  forbidden_phrases: string[];
  output_format: "text" | "json";
  max_words: number | null;
};
export type Check = {
  id: string;
  title: string;
  status: "pass" | "fail" | "review" | "not_checked";
  reason: string;
  evidence: string;
};
export type AIReview = {
  status: "completed" | "error";
  reason?: string;
  model?: string;
  limitation?: string;
  recorded_cost_usd?: number | null;
  feedback?: {
    summary: string;
    criteria: {
      criterion: string;
      status: string;
      score: number | null;
      reason: string;
      evidence: string;
    }[];
    suggestions: string[];
  };
};
export type Evaluation = {
  id: string;
  created_at: string;
  input: EvaluationInput;
  checks: Check[];
  summary: {
    checked: number;
    passed: number;
    failed: number;
    needs_review: number;
  };
  ai_review: AIReview | null;
};
export type SavedEvaluation = Pick<
  Evaluation,
  "id" | "created_at" | "summary"
> & { prompt: string; has_ai_review: boolean };
