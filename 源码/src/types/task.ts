export type TaskSourceType = 'builtin' | 'pasted_text' | 'imported_excel';

export type TaskStatus =
  | 'created'
  | 'parsed'
  | 'criteria_generated'
  | 'test_cases_generated'
  | 'running_conversations'
  | 'conversations_completed'
  | 'evaluating'
  | 'evaluation_completed'
  | 'evidence_extracting'
  | 'reporting'
  | 'completed'
  | 'report_low_confidence'
  | 'failed';

export type RiskLevel = 'normal' | 'major_risk' | 'fatal_risk';

export interface EvaluationTask {
  id: string;
  name: string;
  source_type: TaskSourceType;
  builtin_key?: string;
  raw_instruction: string;
  status: TaskStatus;
  archived_at?: string | null;
  model_endpoint_url?: string;
  model_prompt_version?: string;
  max_turns?: number;
  timeout_seconds?: number;
  total_score?: number;
  risk_level?: RiskLevel;
  failure_reason?: string;
  conversation_count?: number;
  creator?: string;
  created_at: string;
  updated_at: string;
}

export interface ExcelImportTask {
  task_id: string;
  name: string;
  source_type: TaskSourceType;
  raw_instruction_preview: string;
}

export interface ExcelImportRowError {
  row_index: number;
  reason: string;
}

export interface ExcelImportResult {
  imported_count: number;
  skipped_count: number;
  tasks: ExcelImportTask[];
  errors: ExcelImportRowError[];
}

export interface EvaluationJob {
  id: string;
  task_id: string;
  status: 'pending' | 'running' | 'completed' | 'failed' | 'report_low_confidence';
  current_step: string;
  planned_conversation_count: number;
  completed_conversation_count: number;
  failed_conversation_count: number;
  error_message?: string;
  started_at?: string;
  completed_at?: string;
  created_at: string;
}

export interface TaskCreateForm {
  name: string;
  source_type: TaskSourceType;
  builtin_key?: string;
  raw_instruction?: string;
  model_endpoint_url?: string;
  model_prompt_version?: string;
  max_turns: number;
  timeout_seconds: number;
}
