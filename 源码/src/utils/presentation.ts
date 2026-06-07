import axios from 'axios';

export const dimensionLabelMap: Record<string, string> = {
  flow_completion: '流程完成度',
  faq_accuracy: 'FAQ 回答准确性',
  constraint_compliance: '约束遵循',
  branch_handling: '分支处理',
  naturalness: '对话自然度',
  ending_quality: '结束方式合理性',
};

export const visibilityLabelMap: Record<string, string> = {
  user_visible: '用户可见',
  internal_only: '内部诊断',
};

export const booleanResultLabel = (value: boolean) => (value ? '通过' : '未通过');

export const triggeredLabel = (value: boolean) => (value ? '已触发' : '未触发');

export const isDemoTestTask = (name: string) => (
  /smoke|debug|acceptance|sprint|http/i.test(name)
);

export const stripMockMarkers = (content: string) => content.replace(/\[mock\]\s*/gi, '');

export const stripMockPrefix = stripMockMarkers;

export const riskExplanationMap: Record<string, string> = {
  fatal_risk: '说明：本次评测命中了严重风险规则。严重风险表示存在不可忽视的合规或业务风险，需要优先修复，不能只依据总分判断可用性。',
  major_risk: '说明：本次评测发现主要风险，建议修复后再用于正式场景。',
  normal: '说明：本次评测未发现主要风险或严重风险，可继续结合更多场景复测。',
};

const apiErrorMessageMap: Record<string, string> = {
  NEED_MORE_TASK_INFORMATION: '任务指令信息不足，请补充任务目标、关键流程、FAQ 或风险约束。',
  INVALID_TASK_DOMAIN: '当前只支持外呼 / 客服 / 通知类任务指令，请粘贴真实业务任务，而不是开发需求或系统实现说明。',
  TASK_INSTRUCTION_PARSE_FAILED: '任务解析失败，请检查任务指令是否完整。',
  UNSUPPORTED_EXCEL_FILE_TYPE: '请上传 .xlsx 格式的 Excel 文件。',
  EXCEL_REQUIRED_COLUMN_MISSING: 'Excel 中缺少‘任务指令示例’列。',
  NO_IMPORTABLE_EXCEL_TASKS: '未找到可导入的任务指令，请检查表格内容。',
  EXCEL_FILE_REQUIRED: '请上传 .xlsx 格式的 Excel 文件。',
  BUILTIN_TASK_NOT_FOUND: '未找到所选示例任务，请重新选择。',
  TASK_NOT_FOUND: '未找到评测任务，请返回任务列表重新选择。',
  TASK_SPEC_NOT_FOUND: '评测标准尚未生成，请先完成标准生成。',
  TASK_SPEC_NOT_CONFIRMED: '请先确认评测标准，再生成测试用例。',
  CRITERIA_NOT_GENERATED: '评测规则尚未生成，请先完成评测标准生成。',
  TEST_CASES_NOT_GENERATED: '请先生成测试用例，再运行模拟对话。',
  CONVERSATION_NOT_FOUND: '未找到所选对话测试详情。',
  CONVERSATIONS_NOT_COMPLETED: '请先完成模拟对话测试，再开始自动评测。',
  EVALUATION_NOT_COMPLETED: '请先完成自动评测，再生成报告。',
  REPORT_GENERATION_FAILED: '评测报告生成失败，请稍后重试。',
  REPORT_NOT_FOUND: '尚未生成评测报告。',
  MODEL_CONFIG_NOT_CONFIGURED: '后端未配置模型 API',
  MODEL_API_NOT_CONFIGURED: '后端未配置模型 API，无法启动 AI 智能测试。',
  UNSUPPORTED_MODEL_PROVIDER: '当前仅支持 OpenAI-compatible Chat Completions API。',
  AGENT_CONFIG_IN_USE: '该 Agent 已被历史评测使用，不能删除。你可以停用它，避免后续误选。',
  AGENT_CONFIG_ARCHIVED: '该 Agent 已停用，不能用于新的自动对话测试。',
};

export const getFriendlyApiErrorMessage = (
  error: unknown,
  fallback = '请求失败，请稍后重试',
) => {
  if (!axios.isAxiosError(error)) return fallback;
  const apiError = error.response?.data?.error;
  if (apiErrorMessageMap[apiError?.code]) return apiErrorMessageMap[apiError.code];
  if (apiErrorMessageMap[apiError?.message]) return apiErrorMessageMap[apiError.message];
  return apiError?.message || fallback;
};
