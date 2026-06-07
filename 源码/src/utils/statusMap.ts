import { RiskLevel, TaskStatus } from '../types/task';

export const taskStatusMap: Record<TaskStatus, { label: string; color: string }> = {
  created: { label: '待生成标准', color: 'default' },
  parsed: { label: '待生成测试用例', color: 'cyan' },
  criteria_generated: { label: '待生成测试用例', color: 'cyan' },
  test_cases_generated: { label: '待运行模拟对话', color: 'cyan' },
  running_conversations: { label: '模拟对话运行中', color: 'processing' },
  conversations_completed: { label: '待自动评测', color: 'warning' },
  evaluating: { label: '自动评测中', color: 'processing' },
  evaluation_completed: { label: '待生成报告', color: 'warning' },
  evidence_extracting: { label: '证据抽取中', color: 'processing' },
  reporting: { label: '报告生成中', color: 'processing' },
  completed: { label: '报告已生成', color: 'success' },
  report_low_confidence: { label: '低置信度', color: 'warning' },
  failed: { label: '失败', color: 'error' },
};

export const riskLevelMap: Record<RiskLevel, { label: string; color: string }> = {
  normal: { label: '正常', color: '#52c41a' },
  major_risk: { label: '主要风险', color: '#fa8c16' },
  fatal_risk: { label: '严重风险', color: '#f5222d' },
};

export const riskLevelTagColor: Record<RiskLevel, string> = {
  normal: 'success',
  major_risk: 'warning',
  fatal_risk: 'error',
};

export const conversationStatusMap: Record<string, { label: string; color: string }> = {
  pending: { label: '等待中', color: 'default' },
  running: { label: '运行中', color: 'processing' },
  completed: { label: '已完成', color: 'success' },
  failed: { label: '失败', color: 'error' },
};

export const criterionCategoryMap: Record<string, string> = {
  flow: '流程',
  faq: 'FAQ',
  constraint: '约束',
  risk: '风险',
  ending: '结束条件',
};

export const judgeMethodMap: Record<string, string> = {
  rule: '规则检查',
  semantic: '语义判断',
  hybrid: '混合判定',
};

export const severityMap: Record<string, { label: string; color: string }> = {
  normal: { label: '普通', color: 'default' },
  major: { label: '重要', color: 'warning' },
  fatal: { label: '致命', color: 'error' },
};
