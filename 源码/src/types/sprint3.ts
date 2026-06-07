import { EvaluationTask } from './task';

export interface CheckResult {
  id: string;
  task_id: string;
  conversation_id: string;
  criterion_id: string;
  criterion_key: string;
  criterion_name: string;
  category: string;
  passed: boolean;
  triggered: boolean;
  score_delta: number;
  severity: string;
  reason: string;
  evidence_turn_ids: string[];
  judge_method: string;
  evaluator_output?: Record<string, unknown> | null;
  visibility: 'user_visible' | 'internal_only';
  diagnostic_code?: string | null;
  created_at: string;
}

export interface EvidenceItem {
  id: string;
  task_id: string;
  conversation_id: string;
  check_result_id: string;
  criterion_id: string;
  criterion_key: string;
  criterion_name: string;
  turn_ids: string[];
  quote_text: string;
  judgement: string;
  deduction_reason: string;
  created_at: string;
}

export interface EvaluationResult {
  id: string;
  task_id: string;
  conversation_id: string;
  test_case_key: string;
  user_type: string;
  overall_score: number;
  dimension_scores: Record<string, number>;
  risk_level: 'normal' | 'major_risk' | 'fatal_risk';
  task_completed: boolean;
  fatal_rule_hit: boolean;
  summary: string;
  confidence_flags?: string[] | null;
  created_at: string;
}

export interface EvaluationRunResult {
  task: EvaluationTask;
  evaluated_count: number;
  skipped_count: number;
  evaluation_results: EvaluationResult[];
}
