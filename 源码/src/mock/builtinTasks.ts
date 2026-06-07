export interface BuiltinTask {
  id: string;
  key: string;
  name: string;
  description: string;
  goal: string;
  scenario: string;
  task_spec_version: string;
  test_case_count: number;
  flow_node_count: number;
  faq_count: number;
  constraint_count: number;
  fatal_rule_count: number;
  created_at: string;
}

export const mockBuiltinTasks: BuiltinTask[] = [
  {
    id: 'builtin-001',
    key: 'course_live_upgrade',
    name: '课程直播产品升级通知',
    description: '通知机构客户课程发布页新增"标准直播"和"低延迟直播"两个独立选项，并引导客户选择合适的产品。',
    goal: '通知机构客户课程发布页新增直播选项，并在需要实时互动时引导选择低延迟直播',
    scenario: 'B 端客户通知类外呼，适用于课程发布平台向机构客户通知产品升级',
    task_spec_version: 'v1.2',
    test_case_count: 8,
    flow_node_count: 10,
    faq_count: 6,
    constraint_count: 8,
    fatal_rule_count: 5,
    created_at: '2025-05-15T00:00:00Z',
  },
  {
    id: 'builtin-002',
    key: 'delivery_contract_notice',
    name: '飞毛腿骑手合同生效通知',
    description: '通知骑手飞毛腿合同已生效，确认是否可以开始配送，说明单日/多日合同要求。',
    goal: '通知骑手飞毛腿合同已生效，并确认是否可以开始配送',
    scenario: '骑手履约通知类外呼，适用于美团外卖向骑手通知合同生效',
    task_spec_version: 'v1.0',
    test_case_count: 8,
    flow_node_count: 10,
    faq_count: 5,
    constraint_count: 5,
    fatal_rule_count: 4,
    created_at: '2025-05-15T00:00:00Z',
  },
];
