import { existsSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';

const root = resolve(import.meta.dirname, '..');
const failures = [];

const read = (file) => {
  const path = resolve(root, file);
  return existsSync(path) ? readFileSync(path, 'utf8') : '';
};

const requireIncludes = (file, snippet, label) => {
  if (!read(file).includes(snippet)) failures.push(`${label}: ${file} 缺少 ${snippet}`);
};

const requireExcludes = (file, snippet, label) => {
  if (read(file).includes(snippet)) failures.push(`${label}: ${file} 不应包含 ${snippet}`);
};

const requireCount = (file, snippet, expectedCount, label) => {
  const actualCount = read(file).split(snippet).length - 1;
  if (actualCount !== expectedCount) failures.push(`${label}: ${file} 中 ${snippet} 应出现 ${expectedCount} 次，实际为 ${actualCount} 次`);
};

const visibleFiles = [
  'src/views/TaskCreate.tsx',
  'src/views/TaskList.tsx',
  'src/views/TaskRun.tsx',
  'src/views/TaskReport.tsx',
  'src/views/AgentTargetConfig.tsx',
  'src/components/layout/Header.tsx',
  'src/components/task/TaskSpecPanel.tsx',
];

const forbiddenVisibleSnippets = [
  'subtitle="Sprint',
  'message="Sprint',
  '>确认 TaskSpec<',
  '>生成 TaskSpec<',
  'TaskSpec 已确认',
  'title="TaskSpec',
  'title={`EvaluationCriterion',
  'title={`TestCase',
  'title={`Conversation',
  'title={`EvaluationResult',
  'title={`CheckResult',
  'title={`EvidenceItem',
  'Conversation 详情',
  '>运行 Conversation<',
  '>生成 TestCase<',
  '>mock<',
  '[mock]',
];

for (const file of visibleFiles) {
  for (const snippet of forbiddenVisibleSnippets) {
    if (read(file).includes(snippet)) failures.push(`用户可见文案清理: ${file} 仍包含 ${snippet}`);
  }
}

requireIncludes('src/views/TaskCreate.tsx', 'title="新建评测任务"', '新建页标题');
requireIncludes('src/views/TaskCreate.tsx', '选择任务来源', '新建页步骤');
requireIncludes('src/views/TaskCreate.tsx', '生成评测标准', '新建页步骤');
requireIncludes('src/views/TaskCreate.tsx', '确认评测标准', '新建页步骤');
requireIncludes('src/views/TaskCreate.tsx', '进入评测执行', '新建页步骤');
requireIncludes('src/views/TaskCreate.tsx', '使用示例任务', '新建页来源');
requireIncludes('src/views/TaskCreate.tsx', '粘贴自定义任务指令', '新建页来源');
requireIncludes('src/views/TaskCreate.tsx', '上传 Excel 批量导入', 'Excel 导入入口');
requireIncludes('src/views/TaskCreate.tsx', 'Excel 需要包含“任务指令示例”列', 'Excel 必需列说明');
requireIncludes('src/views/TaskCreate.tsx', 'Excel 导入只创建任务，不会自动调用模型生成评测标准。', 'Excel 不自动调用模型说明');
requireIncludes('src/views/TaskCreate.tsx', '上传结果', 'Excel 上传结果展示');
requireIncludes('src/views/TaskCreate.tsx', '去生成评测标准', 'Excel 导入后单任务入口');
requireIncludes('src/api/taskApi.ts', 'importExcelTasks', 'Excel 导入 API 封装');
requireIncludes('src/api/taskApi.ts', '/evaluation-tasks/import-excel', 'Excel 导入 API 路径');
requireExcludes('src/api/taskApi.ts', "'Content-Type': 'multipart/form-data'", 'Excel FormData 上传不手写 multipart Content-Type');
requireIncludes('src/api/request.ts', 'config.data instanceof FormData', 'FormData 上传自动清理 Content-Type');
requireIncludes('src/types/task.ts', 'ExcelImportResult', 'Excel 导入结果类型');
requireIncludes('src/views/TaskList.tsx', 'Excel 导入', '任务列表 Excel 来源展示');
requireIncludes('src/views/TaskRun.tsx', 'Excel 导入', '运行页 Excel 来源展示');
requireIncludes('src/views/TaskCreate.tsx', '正在解析任务指令并生成评测标准...', '自定义任务解析 loading');
requireIncludes('src/utils/presentation.ts', 'NEED_MORE_TASK_INFORMATION', '自定义任务信息不足错误码');
requireIncludes('src/utils/presentation.ts', '任务指令信息不足，请补充任务目标、关键流程、FAQ 或风险约束。', '自定义任务信息不足提示');
requireIncludes('src/utils/presentation.ts', 'TASK_INSTRUCTION_PARSE_FAILED', '自定义任务解析失败错误码');
requireIncludes('src/utils/presentation.ts', '任务解析失败，请检查任务指令是否完整。', '自定义任务解析失败提示');
requireIncludes('src/utils/presentation.ts', 'INVALID_TASK_DOMAIN', '自定义任务领域错误码');
requireIncludes('src/utils/presentation.ts', '当前只支持外呼 / 客服 / 通知类任务指令，请粘贴真实业务任务，而不是开发需求或系统实现说明。', '自定义任务领域错误提示');
requireIncludes('src/utils/presentation.ts', 'UNSUPPORTED_EXCEL_FILE_TYPE', 'Excel 文件格式错误码');
requireIncludes('src/utils/presentation.ts', '请上传 .xlsx 格式的 Excel 文件。', 'Excel 文件格式错误提示');
requireIncludes('src/utils/presentation.ts', 'EXCEL_REQUIRED_COLUMN_MISSING', 'Excel 缺少列错误码');
requireIncludes('src/utils/presentation.ts', 'Excel 中缺少‘任务指令示例’列。', 'Excel 缺少列错误提示');
requireIncludes('src/utils/presentation.ts', 'NO_IMPORTABLE_EXCEL_TASKS', 'Excel 无可导入任务错误码');
requireIncludes('src/utils/presentation.ts', '未找到可导入的任务指令，请检查表格内容。', 'Excel 无可导入任务提示');
requireExcludes('src/utils/presentation.ts', '当前演示版本暂不支持自定义任务自动解析', '自定义任务不再显示暂不支持');
requireExcludes('src/views/TaskCreate.tsx', 'PDF', 'Excel 导入页不出现 PDF 入口');
requireExcludes('src/views/TaskCreate.tsx', '多模型对比', 'Excel 导入页不出现多模型对比入口');
requireExcludes('src/views/TaskCreate.tsx', '登录', 'Excel 导入页不出现登录入口');
requireExcludes('src/components/layout/Header.tsx', '登录', '顶部导航不出现登录入口');
requireIncludes('src/components/task/TaskSpecPanel.tsx', 'title="评测标准"', '标准展示');
requireIncludes('src/views/TaskCreate.tsx', 'title={`评测规则', '规则展示');
requireIncludes('src/views/TaskCreate.tsx', 'const goToPreviousStep = () => setCurrentStep((step) => Math.max(0, step - 1));', '新建任务返回上一步');
requireCount('src/views/TaskCreate.tsx', 'onClick={goToPreviousStep}>返回上一步</Button>', 3, '新建任务第 2 至 4 步返回上一步');
requireIncludes('src/views/TaskCreate.tsx', "onClick={() => navigate('/tasks')}>返回任务列表</Button>", '新建任务第 1 步返回任务列表');

requireIncludes('src/views/TaskList.tsx', 'title="评测任务"', '任务列表标题');
requireIncludes('src/views/TaskList.tsx', '显示测试任务', '测试任务开关');
requireIncludes('src/views/TaskList.tsx', '显示归档任务', '归档任务开关');
requireIncludes('src/views/TaskList.tsx', '归档任务', '任务归档操作');
requireIncludes('src/views/TaskList.tsx', '取消归档', '任务取消归档操作');
requireIncludes('src/views/TaskList.tsx', '归档后任务将从默认列表隐藏，但不会删除历史报告和评测数据。', '任务归档确认文案');
requireIncludes('src/views/TaskList.tsx', 'isDemoTestTask(task.name)', '默认测试任务过滤');
requireIncludes('src/views/TaskList.tsx', '继续评测', '任务列表操作');
requireIncludes('src/views/TaskList.tsx', '查看报告', '任务列表操作');
requireIncludes('src/views/TaskList.tsx', '运行详情', '任务列表操作');
requireIncludes('src/api/taskApi.ts', 'include_archived: includeArchived', '任务列表归档筛选 API 参数');
requireIncludes('src/api/taskApi.ts', 'include_test_tasks: includeTestTasks', '任务列表测试数据筛选 API 参数');
requireIncludes('src/api/taskApi.ts', 'archiveTask', '归档任务 API');
requireIncludes('src/api/taskApi.ts', 'unarchiveTask', '取消归档任务 API');

requireIncludes('src/views/TaskRun.tsx', 'title="评测执行"', '执行页标题');
requireIncludes('src/views/TaskRun.tsx', '生成测试用例', '执行页步骤');
requireIncludes('src/views/TaskRun.tsx', '自动对话测试', '执行页步骤');
requireIncludes('src/views/TaskRun.tsx', '开始自动评测', '执行页步骤');
requireIncludes('src/views/TaskRun.tsx', '生成评测报告', '执行页步骤');
requireIncludes('src/views/TaskRun.tsx', '尚未运行对话测试。点击开始后，系统会使用模拟用户与真实模型 Agent 进行多轮对话。', '自动对话测试运行前说明');
requireIncludes('src/views/TaskRun.tsx', '正在运行真实模型对话测试，预计需要 1-3 分钟。完成后将展示完整对话、规则判断和证据片段。', '自动对话测试运行中说明');
requireIncludes('src/views/TaskRun.tsx', '系统会使用不同类型的模拟用户，与真实模型 Agent 进行多轮对话，用来检查模型是否完成任务、遵守约束并处理风险场景。', '自动对话测试说明');
requireIncludes('src/views/TaskRun.tsx', '自动对话测试（', '自动对话测试模块');
requireIncludes('src/views/TaskRun.tsx', '场景卡片', '场景卡片列表');
requireIncludes('src/views/TaskRun.tsx', '行为策略', '详情区行为策略');
requireIncludes('src/views/TaskRun.tsx', '预期 Agent 表现', '详情区预期表现');
requireIncludes('src/views/TaskRun.tsx', '模拟用户', '对话气泡用户角色');
requireIncludes('src/views/TaskRun.tsx', "selectedAgentConfig?.model_name || '真实模型 Agent'", '对话气泡优先显示被测 Agent 具体模型名');
requireIncludes('src/views/TaskRun.tsx', '总对话数', '自动对话测试统计');
requireIncludes('src/views/TaskRun.tsx', '待评测数', '自动对话测试统计');
requireIncludes('src/views/TaskRun.tsx', '对话测试详情', '执行页详情');
requireIncludes('src/views/TaskRun.tsx', 'stripMockPrefix(turn.content)', '对话文本清理');
requireIncludes('src/views/TaskRun.tsx', 'stripMockMarkers(value)', '执行页证据文本清理');
requireIncludes('src/views/TaskRun.tsx', 'AI 智能测试', 'AI 智能测试模式');
requireIncludes('src/views/TaskRun.tsx', '规则基准测试', '规则基准测试模式');
requireIncludes('src/views/TaskRun.tsx', "agent_source: 'real_model'", '产品流程固定使用真实模型 Agent');
requireIncludes('src/views/TaskRun.tsx', "test_case_source: testMode === 'ai' ? 'llm_generated' : 'rule_based'", '测试用例来源映射');
requireIncludes('src/views/TaskRun.tsx', "user_simulator_source: testMode === 'ai' ? 'llm_based' : 'rule_based'", '用户模拟器来源映射');
requireIncludes('src/views/TaskRun.tsx', "type TestIntensity = 'quick' | 'standard' | 'stress'", '测试强度类型');
requireIncludes('src/views/TaskRun.tsx', '测试强度', '测试强度选择');
requireIncludes('src/views/TaskRun.tsx', '快速测试', '快速测试选项');
requireIncludes('src/views/TaskRun.tsx', '标准测试', '标准测试选项');
requireIncludes('src/views/TaskRun.tsx', '压力测试', '压力测试选项');
requireIncludes('src/views/TaskRun.tsx', "runs_per_case: testIntensityConfig[testIntensity].runsPerCase", '测试强度映射 runs_per_case');
requireIncludes('src/views/TaskRun.tsx', '快速测试将运行约', '快速测试预计文案');
requireIncludes('src/views/TaskRun.tsx', '预计模型调用次数', '模型调用次数预计');
requireIncludes('src/views/TaskRun.tsx', '预计耗时', '预计耗时展示');
requireIncludes('src/views/TaskRun.tsx', '正在运行真实模型对话测试，预计需要 1-3 分钟。完成后将展示完整对话、规则判断和证据片段。', '快速测试运行中提示');
requireIncludes('src/views/TaskRun.tsx', '标准测试调用次数较多，可能需要 5-10 分钟。', '标准测试运行中提示');
requireIncludes('src/views/TaskRun.tsx', '部分场景使用规则用户模拟补齐', '局部兜底提示');
requireIncludes('src/views/TaskRun.tsx', '用户模拟来源', '用户模拟来源展示');
requireIncludes('src/views/TaskRun.tsx', 'AI 模拟', 'AI 用户模拟标签');
requireIncludes('src/views/TaskRun.tsx', '规则兜底', '规则兜底标签');
requireIncludes('src/views/TaskRun.tsx', '被测 Agent', '运行页被测 Agent 文案');
requireIncludes('src/views/TaskRun.tsx', '评测方式：AI 模拟用户自动对话测试', '运行页评测方式说明');
requireIncludes('src/views/TaskRun.tsx', 'agent_config_id: selectedAgentConfigId', '运行页传入被测 Agent 配置');
requireIncludes('src/views/TaskRun.tsx', '请先选择被测 Agent', '运行页未选择 Agent 禁止运行');
requireIncludes('src/views/TaskRun.tsx', 'taskApi.getAgentConfigs()', '运行页默认只加载未停用 Agent');
requireIncludes('src/views/TaskRun.tsx', "onClick={() => navigate('/tasks')}>返回任务列表</Button>", '运行页返回任务列表');
requireIncludes('src/views/TaskRun.tsx', "navigate(`/agent-configs?returnTo=/tasks/${id}/run`)", '运行页 Agent 配置 returnTo');
requireIncludes('src/api/taskApi.ts', 'getAgentConfigs', 'Agent 配置列表 API');
requireIncludes('src/api/taskApi.ts', 'createAgentConfig', 'Agent 配置创建 API');
requireIncludes('src/api/taskApi.ts', 'updateAgentConfig', 'Agent 配置编辑 API');
requireIncludes('src/api/taskApi.ts', 'archiveAgentConfig', 'Agent 配置停用 API');
requireIncludes('src/api/taskApi.ts', 'unarchiveAgentConfig', 'Agent 配置恢复 API');
requireIncludes('src/api/taskApi.ts', 'deleteAgentConfig', 'Agent 配置删除 API');
requireIncludes('src/api/taskApi.ts', 'testAgentConfig', 'Agent 配置连接测试 API');
requireIncludes('src/types/agent.ts', 'api_key_configured', 'Agent API Key 脱敏状态字段');
requireIncludes('src/types/agent.ts', 'archived_at', 'Agent 停用状态字段');
requireIncludes('src/router/index.tsx', "path: 'agent-configs'", 'Agent 配置路由');
requireIncludes('src/components/layout/Sidebar.tsx', '被测 Agent 配置', 'Agent 配置导航入口');
requireIncludes('src/views/AgentTargetConfig.tsx', '被测 Agent 配置', 'Agent 配置页面标题');
requireIncludes('src/views/AgentTargetConfig.tsx', '测试连接', 'Agent 配置连接测试按钮');
requireIncludes('src/views/AgentTargetConfig.tsx', 'editingAgent', 'Agent 配置编辑状态');
requireIncludes('src/views/AgentTargetConfig.tsx', 'showArchivedAgents', '显示已停用 Agent 开关');
requireIncludes('src/views/AgentTargetConfig.tsx', 'archiveAgentConfig', 'Agent 停用操作');
requireIncludes('src/views/AgentTargetConfig.tsx', 'unarchiveAgentConfig', 'Agent 恢复操作');
requireIncludes('src/views/AgentTargetConfig.tsx', 'deleteAgentConfig', 'Agent 删除操作');
requireIncludes('src/views/AgentTargetConfig.tsx', 'AGENT_CONFIG_IN_USE', 'Agent 已使用删除保护提示');
requireIncludes('src/views/AgentTargetConfig.tsx', '留空则保留原密钥，填写则更新密钥。', '编辑 API Key 保留密钥提示');
requireIncludes('src/views/AgentTargetConfig.tsx', '删除后无法恢复。仅未被历史评测使用过的 Agent 可以删除。', 'Agent 删除二次确认文案');
requireIncludes('src/views/AgentTargetConfig.tsx', '停用后，该 Agent 将不会出现在新的评测执行选择中，但历史评测记录不会删除。', 'Agent 停用确认文案');
requireIncludes('src/views/AgentTargetConfig.tsx', '该 Agent 已被历史评测使用，不能删除。你可以停用它，避免后续误选。', 'Agent 使用中删除失败中文提示');
requireIncludes('src/views/AgentTargetConfig.tsx', 'Input.Password', 'Agent API Key 密码输入');
requireIncludes('src/views/AgentTargetConfig.tsx', 'API Key 不会在页面回显明文', 'Agent API Key 不回显说明');
requireIncludes('src/views/AgentTargetConfig.tsx', 'useSearchParams', 'Agent 配置读取 returnTo');
requireIncludes('src/views/AgentTargetConfig.tsx', "requestedReturnTo?.startsWith('/tasks/')", 'Agent 配置限制站内 returnTo');
requireIncludes('src/views/AgentTargetConfig.tsx', '返回评测任务', 'Agent 配置返回评测任务');
requireExcludes('src/views/TaskRun.tsx', '本地模拟 Agent', '页面隐藏内部 MockAgent');
requireExcludes('src/views/TaskRun.tsx', "dataIndex: 'agent_source'", '隐藏 Agent 内部来源');
requireExcludes('src/views/TaskRun.tsx', 'selectedConversation.agent_source', '隐藏 Agent 内部来源');
requireExcludes('src/views/TaskRun.tsx', '模拟对话测试', '统一自动对话测试文案');
requireExcludes('src/views/TaskRun.tsx', '运行模拟对话', '统一自动对话测试文案');
requireExcludes('src/views/TaskRun.tsx', '测试已降级', '局部降级不显示为整体失败');

requireIncludes('src/views/TaskReport.tsx', 'subtitle="查看任务评分、风险证据和优化建议。"', '报告页副标题');
requireIncludes('src/views/TaskReport.tsx', '生成评测报告', '报告生成按钮');
requireIncludes('src/views/TaskReport.tsx', '下载报告 Markdown', '报告下载按钮');
requireIncludes('src/views/TaskReport.tsx', 'Markdown 原文', 'Markdown 展示');
requireIncludes('src/views/TaskReport.tsx', '未发现严重风险', '严重风险空状态');
requireIncludes('src/views/TaskReport.tsx', 'stripMockMarkers(node.evidence_quote)', '关键问题证据清理');
requireIncludes('src/views/TaskReport.tsx', 'stripMockMarkers(item.quote_text)', '报告证据文本清理');
requireIncludes('src/views/TaskReport.tsx', 'stripMockMarkers(markdown.markdown_content)', '下载 Markdown 清理');
requireIncludes('src/views/TaskReport.tsx', 'cleanMarkdownContent', 'Markdown 展示与复制清理');
requireIncludes('src/views/TaskReport.tsx', 'riskExplanationMap[reportJson.risk_level]', '报告风险解释');
requireIncludes('src/views/TaskReport.tsx', 'aggregatedFailedNodes', '关键问题按规则聚合');
requireIncludes('src/views/TaskReport.tsx', '出现次数', '关键问题出现次数');
requireIncludes('src/views/TaskReport.tsx', '累计扣分', '关键问题累计扣分');
requireIncludes('src/views/TaskReport.tsx', "{ title: '评测执行', path: `/tasks/${id}/run` }", '报告页面包屑返回评测执行');
requireIncludes('../backend/app/conversation_services.py', 'user_turn_index', 'MockAgent 轮次参数');

requireIncludes('src/utils/presentation.ts', 'export const isDemoTestTask', '测试任务识别');
requireIncludes('src/utils/presentation.ts', 'export const stripMockPrefix', '对话清理');
requireIncludes('src/utils/presentation.ts', 'export const stripMockMarkers', '多位置 mock 标记清理');
requireIncludes('src/utils/presentation.ts', 'export const riskExplanationMap', '报告风险说明映射');
requireIncludes('src/utils/presentation.ts', 'export const getFriendlyApiErrorMessage', '错误翻译');
requireIncludes('src/utils/presentation.ts', 'flow_completion: \'流程完成度\'', '维度中文映射');

requireIncludes('src/components/task/TaskSpecPanel.tsx', 'Collapse', '评测标准折叠展示');
requireIncludes('src/components/task/TaskSpecPanel.tsx', "defaultActiveKey={['flow', 'fatal']}", '评测标准默认展开项');
requireIncludes('src/components/task/TaskSpecPanel.tsx', '流程要求（${taskSpec.flow_nodes.length}项）', '流程要求数量');
requireIncludes('src/components/task/TaskSpecPanel.tsx', '高风险规则（${taskSpec.fatal_rules.length}项）', '高风险规则数量');
requireIncludes('src/views/TaskCreate.tsx', 'placeholder="例如：飞毛腿骑手合同生效通知评测"', '任务名称示例');
requireIncludes('src/views/TaskCreate.tsx', '建议使用能说明业务场景的名称，方便后续查找和展示。', '任务名称提示');

requireExcludes('src/router/index.tsx', 'TaskReportPlaceholder', '真实路由清理');
requireExcludes('src/router/index.tsx', 'BuiltinTaskLibrary', '真实路由清理');
requireExcludes('src/router/index.tsx', 'CriteriaLibrary', '真实路由清理');
requireExcludes('src/router/index.tsx', 'ModelConfig', '真实路由清理');
requireExcludes('src/router/index.tsx', 'ReportCenter', '真实路由清理');
requireExcludes('src/router/index.tsx', 'SystemSettings', '真实路由清理');

for (const file of visibleFiles) {
  requireExcludes(file, '../mock/', '真实主流程禁止 mock 依赖');
}

requireIncludes('src/api/taskApi.ts', 'timeout: 10 * 60 * 1000', 'Real model conversation batch timeout');
requireIncludes('src/api/taskApi.ts', 'async generateTaskSpec(taskId: string): Promise<GeneratedTaskSpec>', '自定义任务评测标准生成 API');
requireIncludes('src/api/taskApi.ts', "`/evaluation-tasks/${taskId}/task-spec`, undefined, {\n      timeout: 10 * 60 * 1000", '评测标准生成长超时');

if (failures.length > 0) {
  console.error(`P0 Demo Frontend Cleanup 验收失败，共 ${failures.length} 项：`);
  for (const failure of failures) console.error(`- ${failure}`);
  process.exit(1);
}

console.log('P0 Demo Frontend Cleanup 静态验收通过。');
