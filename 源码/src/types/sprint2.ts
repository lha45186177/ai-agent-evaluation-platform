import { EvaluationTask } from './task';

export type AgentSource = 'mock' | 'real_model';
export type TestCaseSource = 'rule_based' | 'llm_generated';
export type UserSimulatorSource = 'rule_based' | 'llm_based';

export interface Sprint2TestCase {
  id: string;
  task_id: string;
  test_case_key: string;
  user_type: string;
  scenario_name: string;
  test_goal: string;
  behavior_strategy: string;
  test_case_source: TestCaseSource;
  user_simulator_source: UserSimulatorSource;
  fallback_reason?: string | null;
  target_criteria_ids: string[];
  user_profile: Record<string, unknown>;
  hidden_information: Record<string, unknown>;
  behavior_script: string[];
  trigger_strategy: string;
  expected_agent_behavior: string;
  stop_condition: string;
  expected_labels: Record<string, unknown>;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface ConversationTurn {
  id: string;
  conversation_id: string;
  turn_number: number;
  speaker: 'agent' | 'user';
  content: string;
  created_at: string;
}

export interface Sprint2Conversation {
  id: string;
  task_id: string;
  test_case_id: string;
  test_case_key: string;
  user_type: string;
  run_index: number;
  agent_source: AgentSource;
  user_simulator_source: UserSimulatorSource;
  fallback_reason?: string | null;
  status: 'pending' | 'running' | 'completed' | 'failed';
  failure_reason?: string | null;
  started_at?: string | null;
  completed_at?: string | null;
  created_at: string;
  turns: ConversationTurn[];
}

export interface GeneratedTestCases {
  task: EvaluationTask;
  generated_count: number;
  requested_test_case_source: TestCaseSource;
  effective_test_case_source: TestCaseSource;
  fallback_reason?: string | null;
  test_cases: Sprint2TestCase[];
}

export interface ConversationRunResult {
  task: EvaluationTask;
  planned_count: number;
  completed_count: number;
  failed_count: number;
  conversations: Sprint2Conversation[];
}

export interface ConversationRunPayload {
  runs_per_case?: number;
  agent_source?: AgentSource;
  user_simulator_source?: UserSimulatorSource;
  agent_config_id?: string;
}

export interface GenerateTestCasesPayload {
  test_case_source: TestCaseSource;
}
