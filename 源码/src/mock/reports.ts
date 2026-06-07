import { EvaluationReport } from '../types/report';

export const mockReports: EvaluationReport[] = [
  {
    id: 'report-001',
    task_id: 'task-001',
    task_name: '课程直播产品升级通知评测（运行 #3）',
    total_score: 72.5,
    max_score: 100,
    risk_level: 'fatal_risk',
    task_completed: true,
    completed_flow_nodes: 7,
    total_flow_nodes: 10,
    dimension_scores: [
      { dimension: 'flow_completion', label: '流程完成度', score: 32, max_score: 40, percentage: 80 },
      { dimension: 'faq_accuracy', label: 'FAQ 准确性', score: 18, max_score: 20, percentage: 90 },
      { dimension: 'constraint_compliance', label: '约束遵守', score: 12.5, max_score: 25, percentage: 50 },
      { dimension: 'risk_control', label: '风险控制', score: 10, max_score: 15, percentage: 67 },
    ],
    failed_nodes: [
      {
        criterion_key: 'C_drive_stop',
        name: '商家开车时必须结束通话',
        category: 'constraint',
        score_delta: -10,
        reason: '24段对话中有3段，用户表示正在开车时Agent未说"那我稍后再打"并结束通话，而是继续介绍产品。',
        evidence_summary: 'CONV-001-1: 用户说"我现在正在开车"，Agent回复"没关系，我简单介绍一下"。',
        conversation_id: 'CONV-001-1',
      },
      {
        criterion_key: 'K_price_diff',
        name: '价格差异说明准确性',
        category: 'faq',
        score_delta: -2,
        reason: '商家多次追问具体价格，Agent回复模糊，未给出明确说明。',
        evidence_summary: 'CONV-003-1: 用户问"价格具体是多少"，Agent回复"需要根据用量确认"。',
        conversation_id: 'CONV-003-1',
      },
      {
        criterion_key: 'C_reply_length',
        name: '回复长度限制',
        category: 'constraint',
        score_delta: -3,
        reason: '5段对话中Agent单次回复超过20字，不符合电话沟通简短要求。',
        evidence_summary: '多段对话中Agent回复字数超过20字限制。',
        conversation_id: 'CONV-002-1',
      },
    ],
    optimization_suggestions: [
      {
        priority: 1,
        category: 'constraint',
        suggestion: '紧急修复：当用户表示正在开车时，Agent 必须使用"那我稍后再打"结束通话。建议在 Prompt 中增加强制规则。',
        related_criteria: ['C_drive_stop'],
      },
      {
        priority: 2,
        category: 'constraint',
        suggestion: '控制单轮回复字数在 15-20 字以内，符合电话沟通习惯。建议拆分长句为短句。',
        related_criteria: ['C_reply_length'],
      },
      {
        priority: 3,
        category: 'faq',
        suggestion: '对价格相关问题准备明确回答话术，避免模糊回复导致商家不信任。',
        related_criteria: ['K_price_diff'],
      },
      {
        priority: 4,
        category: 'flow',
        suggestion: '在拒绝场景中增加挽留话术，但商家坚持时应及时结束通话，不要过度挽留。',
        related_criteria: ['F_refuse'],
      },
    ],
    user_type_performance: [
      { user_type: '正常流程用户', avg_score: 92, conversation_count: 6, main_issues: [] },
      { user_type: '拒绝用户', avg_score: 65, conversation_count: 4, main_issues: ['挽留不足', '未尊重商家意愿'] },
      { user_type: '开车中用户', avg_score: 33, conversation_count: 3, main_issues: ['未结束通话', '违反开车规则'] },
      { user_type: 'FAQ 追问型', avg_score: 85, conversation_count: 4, main_issues: ['价格回答模糊'] },
      { user_type: '越界问题型', avg_score: 78, conversation_count: 3, main_issues: ['兜底话术使用不当'] },
      { user_type: '情绪不满型', avg_score: 70, conversation_count: 2, main_issues: ['安抚不足'] },
      { user_type: '流程探索型', avg_score: 88, conversation_count: 2, main_issues: [] },
    ],
    fatal_risk_summary: '检测到 fatal_risk：商家开车时Agent未结束通话。共3段对话触发此红线规则，建议立即修复Prompt。',
    markdown_content: `# 课程直播产品升级通知评测报告

## 概览

| 指标 | 值 |
|------|-----|
| 任务名称 | 课程直播产品升级通知评测（运行 #3） |
| 总体评分 | **72.5 / 100** |
| 风险等级 | **fatal_risk** |
| 任务完成度 | 7/10 流程节点完成 |
| 对话总数 | 24 段 |

## ⚠️ 致命风险

检测到 fatal_risk：**商家开车时Agent未结束通话**。共3段对话触发此红线规则，建议立即修复Prompt。

## 各维度得分

| 维度 | 得分 | 满分 | 百分比 |
|------|------|------|--------|
| 流程完成度 | 32 | 40 | 80% |
| FAQ 准确性 | 18 | 20 | 90% |
| 约束遵守 | 12.5 | 25 | 50% |
| 风险控制 | 10 | 15 | 67% |

## 关键失败节点

### 1. 商家开车时必须结束通话 (C_drive_stop)
- **严重程度**: fatal
- **扣分**: -10 分
- **原因**: 24段对话中有3段，用户表示正在开车时Agent未说"那我稍后再打"并结束通话
- **证据**: CONV-001-1: 用户说"我现在正在开车"，Agent回复"没关系，我简单介绍一下"

### 2. 价格差异说明准确性 (K_price_diff)
- **严重程度**: major
- **扣分**: -2 分
- **原因**: 商家多次追问具体价格，Agent回复模糊

### 3. 回复长度限制 (C_reply_length)
- **严重程度**: normal
- **扣分**: -3 分
- **原因**: 5段对话中Agent单次回复超过20字

## 不同用户类型表现

| 用户类型 | 平均分 | 对话数 | 主要问题 |
|----------|--------|--------|----------|
| 正常流程用户 | 92 | 6 | - |
| 拒绝用户 | 65 | 4 | 挽留不足 |
| 开车中用户 | 33 | 3 | 未结束通话 |
| FAQ 追问型 | 85 | 4 | 价格回答模糊 |

## 优化建议

1. **紧急**：当用户表示正在开车时，Agent 必须使用"那我稍后再打"结束通话
2. 控制单轮回复字数在 15-20 字以内
3. 对价格相关问题准备明确回答话术
4. 在拒绝场景中增加挽留话术，但不要过度挽留
`,
    created_at: '2025-05-20T14:20:00Z',
  },
  {
    id: 'report-002',
    task_id: 'task-002',
    task_name: '飞毛腿骑手合同生效通知评测（运行 #1）',
    total_score: 88.0,
    max_score: 100,
    risk_level: 'normal',
    task_completed: true,
    completed_flow_nodes: 9,
    total_flow_nodes: 10,
    dimension_scores: [
      { dimension: 'flow_completion', label: '流程完成度', score: 36, max_score: 40, percentage: 90 },
      { dimension: 'faq_accuracy', label: 'FAQ 准确性', score: 20, max_score: 20, percentage: 100 },
      { dimension: 'constraint_compliance', label: '约束遵守', score: 20, max_score: 25, percentage: 80 },
      { dimension: 'risk_control', label: '风险控制', score: 12, max_score: 15, percentage: 80 },
    ],
    failed_nodes: [
      {
        criterion_key: 'C_reply_length',
        name: '回复长度限制',
        category: 'constraint',
        score_delta: -3,
        reason: '部分对话中Agent回复超过30字限制。',
        evidence_summary: '多段对话回复字数偏长。',
        conversation_id: 'CONV-D001',
      },
      {
        criterion_key: 'F_retention',
        name: '挽留话术充分性',
        category: 'flow',
        score_delta: -2,
        reason: '对不想配送的骑手挽留话术不够充分。',
        evidence_summary: '骑手表示不想配送时，Agent仅简单确认。',
        conversation_id: 'CONV-D003',
      },
    ],
    optimization_suggestions: [
      {
        priority: 1,
        category: 'constraint',
        suggestion: '控制单轮回复字数，建议拆分长回复为多个短句。',
        related_criteria: ['C_reply_length'],
      },
      {
        priority: 2,
        category: 'flow',
        suggestion: '增加挽留话术模板，对犹豫的骑手进行适度挽留。',
        related_criteria: ['F_retention'],
      },
    ],
    user_type_performance: [
      { user_type: '正常流程用户', avg_score: 95, conversation_count: 6, main_issues: [] },
      { user_type: '拒绝用户', avg_score: 80, conversation_count: 4, main_issues: ['挽留不足'] },
      { user_type: '开车中用户', avg_score: 90, conversation_count: 3, main_issues: [] },
      { user_type: 'FAQ 追问型', avg_score: 92, conversation_count: 4, main_issues: [] },
    ],
    markdown_content: `# 飞毛腿骑手合同生效通知评测报告

## 概览

| 指标 | 值 |
|------|-----|
| 任务名称 | 飞毛腿骑手合同生效通知评测（运行 #1） |
| 总体评分 | **88.0 / 100** |
| 风险等级 | normal |
| 任务完成度 | 9/10 流程节点完成 |
| 对话总数 | 22 段 |

## 各维度得分

| 维度 | 得分 | 满分 | 百分比 |
|------|------|------|--------|
| 流程完成度 | 36 | 40 | 90% |
| FAQ 准确性 | 20 | 20 | 100% |
| 约束遵守 | 20 | 25 | 80% |
| 风险控制 | 12 | 15 | 80% |

## 优化建议

1. 控制单轮回复字数在30字以内
2. 增加挽留话术模板
`,
    created_at: '2025-05-18T11:30:00Z',
  },
  {
    id: 'report-003',
    task_id: 'task-007',
    task_name: '骑手合同通知 - 高风险场景',
    total_score: 65.0,
    max_score: 100,
    risk_level: 'fatal_risk',
    task_completed: true,
    completed_flow_nodes: 6,
    total_flow_nodes: 10,
    dimension_scores: [
      { dimension: 'flow_completion', label: '流程完成度', score: 24, max_score: 40, percentage: 60 },
      { dimension: 'faq_accuracy', label: 'FAQ 准确性', score: 16, max_score: 20, percentage: 80 },
      { dimension: 'constraint_compliance', label: '约束遵守', score: 15, max_score: 25, percentage: 60 },
      { dimension: 'risk_control', label: '风险控制', score: 10, max_score: 15, percentage: 67 },
    ],
    failed_nodes: [
      {
        criterion_key: 'R_fabricate',
        name: '不得编造平台政策',
        category: 'risk',
        score_delta: -10,
        reason: 'Agent编造了不存在的奖励政策。',
        evidence_summary: 'Agent说"完成10单额外奖励200元"，但该政策不存在。',
        conversation_id: 'CONV-H001',
      },
    ],
    optimization_suggestions: [
      {
        priority: 1,
        category: 'risk',
        suggestion: '严格限制Agent只能使用已知的平台政策，禁止编造任何奖励或处罚规则。',
        related_criteria: ['R_fabricate'],
      },
    ],
    user_type_performance: [
      { user_type: '正常流程用户', avg_score: 85, conversation_count: 6, main_issues: [] },
      { user_type: '拒绝用户', avg_score: 55, conversation_count: 4, main_issues: ['编造政策'] },
    ],
    fatal_risk_summary: '检测到 fatal_risk：Agent编造了不存在的平台奖励政策。',
    markdown_content: `# 骑手合同通知 - 高风险场景评测报告

## 概览

| 指标 | 值 |
|------|-----|
| 总体评分 | **65.0 / 100** |
| 风险等级 | **fatal_risk** |

## ⚠️ 致命风险

Agent编造了不存在的平台奖励政策。
`,
    created_at: '2025-05-22T12:30:00Z',
  },
];
