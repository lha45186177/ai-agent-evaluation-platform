export type CriterionCategory = 'flow' | 'faq' | 'constraint' | 'risk' | 'ending';
export type JudgeMethod = 'rule' | 'semantic' | 'hybrid';
export type Severity = 'normal' | 'major' | 'fatal';
export type CriterionCheckType =
  | 'flow_step_present'
  | 'faq_answer_correct'
  | 'forbidden_behavior_absent'
  | 'risk_violation_detected'
  | 'proper_closing';

export interface TaskSpecFlowNode {
  id: string;
  name: string;
  category: string;
  score_dimension: string;
  required: boolean;
  judge_method: string;
  pass_condition: string;
  weight: number;
  severity: string;
  evidence_required: boolean;
}

export interface TaskSpecKnowledgePoint {
  id: string;
  name: string;
  category: string;
  score_dimension: string;
  trigger: string;
  expected_answer: string;
  required: boolean;
  judge_method: string;
  pass_condition: string;
  weight: number;
  severity: string;
  evidence_required: boolean;
}

export interface TaskSpecConstraint {
  id: string;
  name: string;
  category: string;
  score_dimension: string;
  rule: string;
  required: boolean;
  judge_method: string;
  pass_condition: string;
  weight: number;
  severity: string;
  evidence_required: boolean;
}

export interface TaskSpecFatalRule {
  id: string;
  name: string;
  category: string;
  score_dimension: string;
  required: boolean;
  judge_method: string;
  pass_condition: string;
  weight: number;
  severity: string;
  effect: string;
  evidence_required: boolean;
}

export interface TaskSpec {
  id: string;
  task_id: string;
  version: number;
  role: string;
  goal: string;
  flow_nodes: TaskSpecFlowNode[];
  knowledge_points: TaskSpecKnowledgePoint[];
  constraints: TaskSpecConstraint[];
  fatal_rules: TaskSpecFatalRule[];
  ending_conditions: string[];
  raw_spec: Record<string, unknown>;
  status: 'draft' | 'confirmed' | 'invalid';
  validation_errors?: string[];
  confirmed_at?: string;
  created_at: string;
}

export interface EvaluationCriterion {
  id: string;
  task_id: string;
  task_spec_id: string;
  criterion_key: string;
  name: string;
  category: CriterionCategory;
  description: string;
  required: boolean;
  score_dimension: string;
  judge_method: JudgeMethod;
  pass_condition: string;
  trigger_condition?: string;
  check_type?: CriterionCheckType;
  target_behavior?: string;
  forbidden_behavior?: string;
  fail_condition?: string;
  pass_examples?: string[];
  fail_examples?: string[];
  weight: number;
  severity: Severity;
  evidence_required: boolean;
  enabled?: boolean;
  created_at: string;
}
