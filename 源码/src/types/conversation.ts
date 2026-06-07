import { RiskLevel } from './task';

export type ConversationStatus = 'pending' | 'running' | 'completed' | 'failed';

export interface ConversationTurn {
  id: string;
  conversation_id: string;
  turn_number: number;
  role: 'user' | 'agent';
  content: string;
  timestamp: string;
  latency_ms?: number;
}

export interface CheckResult {
  id: string;
  conversation_id: string;
  criterion_id: string;
  criterion_key: string;
  criterion_name: string;
  category: string;
  passed: boolean;
  score_delta: number;
  reason: string;
  evidence_turn_ids: string[];
  severity: string;
  judge_method: string;
}

export interface EvidenceItem {
  id: string;
  conversation_id: string;
  turn_ids: string[];
  criterion_id: string;
  criterion_key: string;
  reason: string;
  quote_text: string;
  turn_details: {
    turn_number: number;
    role: 'user' | 'agent';
    content: string;
  }[];
}

export interface Conversation {
  id: string;
  task_id: string;
  test_case_id: string;
  test_case_key: string;
  test_case_name: string;
  user_type: string;
  user_profile: string;
  status: ConversationStatus;
  total_score: number;
  max_score: number;
  risk_level: RiskLevel;
  turn_count: number;
  turns: ConversationTurn[];
  check_results: CheckResult[];
  evidence_items: EvidenceItem[];
  error_message?: string;
  started_at?: string;
  completed_at?: string;
  created_at: string;
}
