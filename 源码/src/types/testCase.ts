export interface TestCase {
  id: string;
  task_id: string;
  test_case_key: string;
  name: string;
  user_type: string;
  user_profile: string;
  hidden_information?: string;
  behavior_script: string;
  trigger_strategy: string;
  expected_agent_behavior: string;
  stop_condition: string;
  target_criteria_ids: string[];
  expected_triggered_criteria?: string[];
  expected_passed_criteria?: string[];
  expected_failed_criteria?: string[];
  expected_risk_level?: string;
  expected_evidence?: string;
  expected_evidence_turns?: number[];
  human_label_result?: string;
  conversation_count: number;
  created_at: string;
}
