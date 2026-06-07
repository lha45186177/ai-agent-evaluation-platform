import { RiskLevel } from './task';
import { EvaluationTask } from './task';

export interface DimensionScore {
  dimension: string;
  label: string;
  score: number;
  max_score: number;
  percentage: number;
}

export interface FailedNode {
  criterion_key: string;
  name: string;
  category: string;
  score_delta: number;
  reason: string;
  evidence_summary: string;
  conversation_id: string;
}

export interface OptimizationSuggestion {
  priority: number;
  category: string;
  suggestion: string;
  related_criteria: string[];
}

export interface UserTypePerformance {
  user_type: string;
  avg_score: number;
  conversation_count: number;
  main_issues: string[];
}

export interface EvaluationReport {
  id: string;
  task_id: string;
  task_name: string;
  total_score: number;
  max_score: number;
  risk_level: RiskLevel;
  task_completed: boolean;
  completed_flow_nodes: number;
  total_flow_nodes: number;
  dimension_scores: DimensionScore[];
  failed_nodes: FailedNode[];
  optimization_suggestions: OptimizationSuggestion[];
  user_type_performance: UserTypePerformance[];
  fatal_risk_summary?: string;
  markdown_content: string;
  created_at: string;
}

export interface ReportTaskInfo {
  task_id: string;
  task_name: string;
  source_type: string;
  builtin_key?: string | null;
  role?: string | null;
  goal?: string | null;
}

export interface TaskCompletionSummary {
  completed_conversations: number;
  total_conversations: number;
  completion_rate: number;
  summary: string;
}

export interface ReportFailedNode {
  criterion_id: string;
  criterion_key: string;
  criterion_name: string;
  category: string;
  severity: string;
  score_delta: number;
  reason: string;
  conversation_id: string;
  test_case_key: string;
  user_type: string;
  evidence_quote: string;
}

export interface ReportEvidenceItem {
  id: string;
  conversation_id: string;
  check_result_id: string;
  criterion_id: string;
  criterion_key: string;
  criterion_name: string;
  turn_ids: string[];
  quote_text: string;
  judgement: string;
  deduction_reason: string;
}

export interface ReportUserTypeBreakdown {
  user_type: string;
  avg_score: number;
  conversation_count: number;
  risk_level: RiskLevel;
  main_issues: string[];
}

export interface ReportOptimizationSuggestion {
  priority: number;
  category: string;
  suggestion: string;
  related_criteria: string[];
}

export interface ReportJson {
  task_info: ReportTaskInfo;
  overall_score: number;
  dimension_scores: Record<string, number>;
  risk_level: RiskLevel;
  fatal_summary: string;
  task_completion_summary: TaskCompletionSummary;
  key_failed_nodes: ReportFailedNode[];
  evidence_items: ReportEvidenceItem[];
  deduction_reasons: string[];
  user_type_breakdown: ReportUserTypeBreakdown[];
  optimization_suggestions: ReportOptimizationSuggestion[];
}

export interface TaskReport {
  id: string;
  task_id: string;
  report_type: 'markdown';
  status: 'pending' | 'generated' | 'failed';
  overall_score: number | null;
  dimension_scores: Record<string, number> | null;
  risk_level: RiskLevel | null;
  fatal_summary: string | null;
  user_type_breakdown: ReportUserTypeBreakdown[] | null;
  report_json: ReportJson | null;
  markdown_content: string | null;
  failure_reason: string | null;
  generated_at: string | null;
  created_at: string;
  task: EvaluationTask;
}

export interface ReportMarkdownRead {
  report_id: string;
  task_id: string;
  markdown_content: string;
}
