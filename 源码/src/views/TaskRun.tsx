import React, { useEffect, useMemo, useState } from 'react';
import { Alert, Button, Card, Descriptions, Empty, Radio, Select, Space, Spin, Steps, Table, Tag, Typography, message } from 'antd';
import { AuditOutlined, EyeOutlined, FileTextOutlined, LeftOutlined, PlayCircleOutlined, ReloadOutlined, ThunderboltOutlined } from '@ant-design/icons';
import { useNavigate, useParams } from 'react-router-dom';
import PageHeader from '../components/common/PageHeader';
import RiskTag from '../components/common/RiskTag';
import StatusTag from '../components/common/StatusTag';
import { reportApi } from '../api/reportApi';
import { taskApi } from '../api/taskApi';
import { EvaluationTask } from '../types/task';
import { AgentConfig } from '../types/agent';
import { ModelConfigStatus } from '../types/model';
import { Sprint2Conversation, Sprint2TestCase } from '../types/sprint2';
import { CheckResult, EvaluationResult, EvidenceItem } from '../types/sprint3';
import { conversationStatusMap } from '../utils/statusMap';
import {
  booleanResultLabel,
  getFriendlyApiErrorMessage,
  stripMockMarkers,
  stripMockPrefix,
  triggeredLabel,
} from '../utils/presentation';
import './TaskRun.css';

const { Paragraph, Text } = Typography;

const taskStepMap: Record<string, number> = {
  created: 0,
  parsed: 0,
  criteria_generated: 0,
  test_cases_generated: 1,
  running_conversations: 1,
  conversations_completed: 2,
  evaluating: 2,
  evaluation_completed: 3,
  reporting: 3,
  completed: 4,
};

const riskPriority: Record<EvaluationResult['risk_level'], number> = {
  normal: 0,
  major_risk: 1,
  fatal_risk: 2,
};

const taskSourceLabelMap: Record<string, string> = {
  builtin: '示例任务',
  pasted_text: '自定义指令',
  imported_excel: 'Excel 导入',
};

type TestIntensity = 'quick' | 'standard' | 'stress';

const testIntensityConfig: Record<TestIntensity, {
  label: string;
  runsPerCase: number;
  duration: string;
  description: string;
  runningMessage: string;
}> = {
  quick: {
    label: '快速测试',
    runsPerCase: 1,
    duration: '1-3 分钟',
    description: '快速测试将运行约 8 段对话，适合快速验证，预计 1-3 分钟。',
    runningMessage: '正在运行真实模型对话测试，预计需要 1-3 分钟。完成后将展示完整对话、规则判断和证据片段。',
  },
  standard: {
    label: '标准测试',
    runsPerCase: 3,
    duration: '5-10 分钟',
    description: '标准测试调用次数较多，可能需要 5-10 分钟。',
    runningMessage: '标准测试调用次数较多，可能需要 5-10 分钟。',
  },
  stress: {
    label: '压力测试',
    runsPerCase: 5,
    duration: '10-20 分钟',
    description: '压力测试将运行约 40 段对话，用于观察更高强度下的稳定性，预计 10-20 分钟。',
    runningMessage: '正在运行压力测试，真实模型调用次数较多，预计需要 10-20 分钟。',
  },
};

const getScenarioStatus = (scenarioConversations: Sprint2Conversation[]) => {
  if (scenarioConversations.length === 0) return { label: '待运行', color: 'default' };
  if (scenarioConversations.some((conversation) => conversation.status === 'running')) return { label: '运行中', color: 'processing' };
  if (scenarioConversations.some((conversation) => conversation.status === 'failed')) return { label: '失败', color: 'error' };
  if (scenarioConversations.every((conversation) => conversation.status === 'completed')) return { label: '已完成', color: 'success' };
  return { label: '待运行', color: 'default' };
};

const TaskRun: React.FC = () => {
  const navigate = useNavigate();
  const { id = '' } = useParams<{ id: string }>();
  const [task, setTask] = useState<EvaluationTask>();
  const [testCases, setTestCases] = useState<Sprint2TestCase[]>([]);
  const [conversations, setConversations] = useState<Sprint2Conversation[]>([]);
  const [evaluationResults, setEvaluationResults] = useState<EvaluationResult[]>([]);
  const [testMode, setTestMode] = useState<'ai' | 'rule'>('ai');
  const [testIntensity, setTestIntensity] = useState<TestIntensity>('quick');
  const [modelConfigStatus, setModelConfigStatus] = useState<ModelConfigStatus>();
  const [agentConfigs, setAgentConfigs] = useState<AgentConfig[]>([]);
  const [selectedAgentConfigId, setSelectedAgentConfigId] = useState<string>();
  const [fallbackNotice, setFallbackNotice] = useState<string>();
  const [selectedTestCaseKey, setSelectedTestCaseKey] = useState<string>();
  const [selectedConversation, setSelectedConversation] = useState<Sprint2Conversation>();
  const [checkResults, setCheckResults] = useState<CheckResult[]>([]);
  const [evidenceItems, setEvidenceItems] = useState<EvidenceItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [running, setRunning] = useState(false);
  const [evaluating, setEvaluating] = useState(false);
  const [generatingReport, setGeneratingReport] = useState(false);

  const loadData = async () => {
    setLoading(true);
    try {
      const [taskData, testCaseData, conversationData, evaluationData, modelStatus, agentData] = await Promise.all([
        taskApi.getTaskById(id),
        taskApi.getTestCases(id),
        taskApi.getConversations(id),
        taskApi.getEvaluationResults(id),
        taskApi.getModelConfigStatus(),
        taskApi.getAgentConfigs(),
      ]);
      setTask(taskData);
      setTestCases(testCaseData);
      setConversations(conversationData);
      setEvaluationResults(evaluationData);
      setModelConfigStatus(modelStatus);
      setAgentConfigs(agentData);
      setSelectedAgentConfigId((current) => current || agentData[0]?.id);
    } catch (error) {
      message.error(getFriendlyApiErrorMessage(error, '无法加载评测执行数据'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [id]);

  const generateTestCases = async () => {
    setGenerating(true);
    try {
      const result = await taskApi.generateTestCases(id, {
        test_case_source: testMode === 'ai' ? 'llm_generated' : 'rule_based',
      });
      setTask(result.task);
      setTestCases(result.test_cases);
      setFallbackNotice(result.fallback_reason || undefined);
      message.success(`已生成 ${result.generated_count} 个测试用例`);
    } catch (error) {
      message.error(getFriendlyApiErrorMessage(error, '生成测试用例失败'));
    } finally {
      setGenerating(false);
    }
  };

  const runConversations = async () => {
    if (!selectedAgentConfigId) {
      message.error('请先选择被测 Agent');
      return;
    }
    setRunning(true);
    setSelectedTestCaseKey(undefined);
    setSelectedConversation(undefined);
    setCheckResults([]);
    setEvidenceItems([]);
    setEvaluationResults([]);
    try {
      const result = await taskApi.runConversations(id, {
        agent_source: 'real_model',
        agent_config_id: selectedAgentConfigId,
        user_simulator_source: testMode === 'ai' ? 'llm_based' : 'rule_based',
        runs_per_case: testIntensityConfig[testIntensity].runsPerCase,
      });
      setTask(result.task);
      setConversations(result.conversations);
      setFallbackNotice(undefined);
      message.success(`对话测试完成：成功 ${result.completed_count} 段，失败 ${result.failed_count} 段`);
    } catch (error) {
      message.error(getFriendlyApiErrorMessage(error, '运行对话测试失败'));
    } finally {
      setRunning(false);
    }
  };

  const evaluateTask = async () => {
    setEvaluating(true);
    try {
      const result = await taskApi.evaluateTask(id);
      setTask(result.task);
      setEvaluationResults(result.evaluation_results);
      message.success(`自动评测完成：已评测 ${result.evaluated_count} 段，跳过 ${result.skipped_count} 段`);
      if (selectedConversation) {
        const [checks, evidence] = await Promise.all([
          taskApi.getCheckResults(selectedConversation.id),
          taskApi.getEvidenceItems(selectedConversation.id),
        ]);
        setCheckResults(checks);
        setEvidenceItems(evidence);
      }
    } catch (error) {
      message.error(getFriendlyApiErrorMessage(error, '自动评测失败'));
    } finally {
      setEvaluating(false);
    }
  };

  const generateReport = async () => {
    setGeneratingReport(true);
    try {
      await reportApi.generateReport(id);
      message.success('评测报告已生成');
      navigate(`/tasks/${id}/report`);
    } catch (error) {
      message.error(getFriendlyApiErrorMessage(error, '评测报告生成失败'));
    } finally {
      setGeneratingReport(false);
    }
  };

  const openConversation = async (conversation: Sprint2Conversation) => {
    try {
      const [detail, checks, evidence] = await Promise.all([
        taskApi.getConversation(conversation.id),
        taskApi.getCheckResults(conversation.id),
        taskApi.getEvidenceItems(conversation.id),
      ]);
      setSelectedConversation(detail);
      setCheckResults(checks);
      setEvidenceItems(evidence);
    } catch (error) {
      message.error(getFriendlyApiErrorMessage(error, '无法加载对话测试详情'));
    }
  };

  const completedConversationCount = conversations.filter((conversation) => conversation.status === 'completed').length;
  const failedConversationCount = conversations.filter((conversation) => conversation.status === 'failed').length;
  const resultByConversation = useMemo(
    () => new Map(evaluationResults.map((result) => [result.conversation_id, result])),
    [evaluationResults],
  );
  const testCaseByKey = useMemo(
    () => new Map(testCases.map((testCase) => [testCase.test_case_key, testCase])),
    [testCases],
  );
  const conversationsByTestCase = useMemo(() => {
    const groupedConversations = new Map<string, Sprint2Conversation[]>();
    conversations.forEach((conversation) => {
      const scenarioConversations = groupedConversations.get(conversation.test_case_key) || [];
      scenarioConversations.push(conversation);
      groupedConversations.set(conversation.test_case_key, scenarioConversations);
    });
    groupedConversations.forEach((scenarioConversations) => {
      scenarioConversations.sort((left, right) => left.run_index - right.run_index);
    });
    return groupedConversations;
  }, [conversations]);
  const selectedTestCase = selectedTestCaseKey ? testCaseByKey.get(selectedTestCaseKey) : undefined;
  const selectedScenarioConversations = selectedTestCase
    ? conversationsByTestCase.get(selectedTestCase.test_case_key) || []
    : [];
  const selectedEvaluationResult = selectedConversation
    ? resultByConversation.get(selectedConversation.id)
    : undefined;
  const selectedAgentConfig = agentConfigs.find((agentConfig) => agentConfig.id === selectedAgentConfigId);
  const pendingEvaluationCount = Math.max(0, completedConversationCount - evaluationResults.length);
  const estimatedScenarioCount = testCases.length || 8;
  const estimatedConversationCount = estimatedScenarioCount * testIntensityConfig[testIntensity].runsPerCase;
  const estimatedModelCallMin = estimatedConversationCount * (testMode === 'ai' ? 8 : 4);
  const estimatedModelCallMax = estimatedConversationCount * (testMode === 'ai' ? 13 : 7);
  const fallbackConversationCount = conversations.filter((conversation) => conversation.fallback_reason).length;
  const selectedSimulatorLabel = selectedConversation?.fallback_reason || selectedConversation?.user_simulator_source === 'rule_based'
    ? '规则兜底'
    : 'AI 模拟';
  const isRunStep = testCases.length > 0 && completedConversationCount === 0 && evaluationResults.length === 0;
  const actionDisabled = (!modelConfigStatus?.configured && testMode === 'ai') || (isRunStep && !selectedAgentConfigId);

  const getScenarioRisk = (testCaseKey: string) => {
    const scenarioResults = (conversationsByTestCase.get(testCaseKey) || [])
      .map((conversation) => resultByConversation.get(conversation.id))
      .filter((result): result is EvaluationResult => Boolean(result));
    if (scenarioResults.length === 0) return undefined;
    return scenarioResults.reduce((highestRisk, result) => (
      riskPriority[result.risk_level] > riskPriority[highestRisk.risk_level] ? result : highestRisk
    )).risk_level;
  };

  const selectScenario = async (testCase: Sprint2TestCase) => {
    setSelectedTestCaseKey(testCase.test_case_key);
    const scenarioConversations = conversationsByTestCase.get(testCase.test_case_key) || [];
    if (scenarioConversations.length > 0) {
      await openConversation(scenarioConversations[0]);
      return;
    }
    setSelectedConversation(undefined);
    setCheckResults([]);
    setEvidenceItems([]);
  };

  const evidenceTurnSummary = (evidence: EvidenceItem) => {
    if (!selectedConversation) return '-';
    const evidenceTurnIds = new Set(evidence.turn_ids);
    return selectedConversation.turns
      .filter((turn) => evidenceTurnIds.has(turn.id))
      .map((turn) => `${turn.speaker === 'agent' ? (selectedAgentConfig?.model_name || '真实模型 Agent') : '模拟用户'}第 ${turn.turn_number} 轮`)
      .join('、') || '-';
  };

  const currentAction = useMemo(() => {
    if (task?.status === 'completed') {
      return {
        label: '查看报告',
        description: '报告已生成，可以查看评分、风险证据和优化建议。',
        icon: <FileTextOutlined />,
        loading: false,
        onClick: () => navigate(`/tasks/${id}/report`),
      };
    }
    if (evaluationResults.length > 0 || task?.status === 'evaluation_completed') {
      return {
        label: '生成评测报告',
        description: '系统会汇总分数、风险、证据和优化建议。',
        icon: <FileTextOutlined />,
        loading: generatingReport,
        onClick: generateReport,
      };
    }
    if (completedConversationCount > 0) {
      return {
        label: '开始自动评测',
        description: '系统会根据任务标准检查 Agent 是否完成任务、是否违规。',
        icon: <AuditOutlined />,
        loading: evaluating,
        onClick: evaluateTask,
      };
    }
    if (testCases.length > 0) {
      return {
        label: '开始自动对话测试',
        description: '系统会使用不同类型的模拟用户，与真实模型 Agent 进行多轮对话，用来检查模型是否完成任务、遵守约束并处理风险场景。',
        icon: <PlayCircleOutlined />,
        loading: running,
        onClick: runConversations,
      };
    }
    return {
      label: '生成测试用例',
      description: '系统会创建不同类型的虚拟用户，用来覆盖正常、拒绝、忙碌、FAQ、越界和高风险场景。',
      icon: <ThunderboltOutlined />,
      loading: generating,
      onClick: generateTestCases,
    };
  }, [
    completedConversationCount,
    evaluationResults.length,
    evaluating,
    generating,
    generatingReport,
    id,
    navigate,
    running,
    selectedAgentConfigId,
    testIntensity,
    testMode,
    task?.status,
    testCases.length,
  ]);

  if (loading) return <Spin />;

  return (
    <div>
      <PageHeader
        title="评测执行"
        subtitle="通过测试场景、自动对话测试和自动评测，检查 Agent 是否遵守任务指令。"
        extra={(
          <Space>
            <Button icon={<LeftOutlined />} onClick={() => navigate('/tasks')}>返回任务列表</Button>
            <Button icon={<ReloadOutlined />} onClick={loadData}>刷新</Button>
          </Space>
        )}
      />

      {task && (
        <Card size="small" style={{ marginBottom: 16 }}>
          <Descriptions column={3} size="small">
            <Descriptions.Item label="任务名称">{task.name}</Descriptions.Item>
            <Descriptions.Item label="当前状态"><StatusTag status={task.status} /></Descriptions.Item>
            <Descriptions.Item label="任务来源">{taskSourceLabelMap[task.source_type] || task.source_type}</Descriptions.Item>
          </Descriptions>
        </Card>
      )}

      <Card size="small" style={{ marginBottom: 16 }}>
        <Steps
          current={taskStepMap[task?.status || 'created'] ?? 0}
          items={[
            { title: '生成测试用例' },
            { title: '自动对话测试' },
            { title: '自动评测' },
            { title: '生成报告' },
          ]}
        />
      </Card>

      <Card title="当前操作" size="small" style={{ marginBottom: 16 }}>
        <Paragraph type="secondary">{currentAction.description}</Paragraph>
        <Button
          type="primary"
          icon={currentAction.icon}
          loading={currentAction.loading}
          disabled={actionDisabled}
          onClick={currentAction.onClick}
        >
          {currentAction.label}
        </Button>
      </Card>

      <Card title="测试配置" size="small" style={{ marginBottom: 16 }}>
        <Space direction="vertical" size={8}>
          <Radio.Group
            value={testMode}
            onChange={(event) => setTestMode(event.target.value)}
            optionType="button"
            buttonStyle="solid"
          >
            <Radio.Button value="ai" disabled={!modelConfigStatus?.configured}>AI 智能测试</Radio.Button>
            <Radio.Button value="rule">规则基准测试</Radio.Button>
          </Radio.Group>
          <Space direction="vertical" size={6}>
            <Text strong>测试强度</Text>
            <Radio.Group
              value={testIntensity}
              onChange={(event) => setTestIntensity(event.target.value)}
              optionType="button"
              buttonStyle="solid"
            >
              <Radio.Button value="quick">快速测试</Radio.Button>
              <Radio.Button value="standard">标准测试</Radio.Button>
              <Radio.Button value="stress">压力测试</Radio.Button>
            </Radio.Group>
          </Space>
          <Text type="secondary">
            {testMode === 'ai'
              ? '系统会根据当前任务自动生成测试场景，并使用 AI 模拟不同类型用户与真实模型 Agent 对话。'
              : '使用规则测试模板和规则用户模拟，用于开发验证和回归测试；被测 Agent 仍为真实模型。'}
          </Text>
          <Space direction="vertical" size={6}>
            <Text strong>被测 Agent</Text>
            <Space wrap>
              <Select
                style={{ minWidth: 320 }}
                placeholder="请先选择被测 Agent"
                value={selectedAgentConfigId}
                onChange={setSelectedAgentConfigId}
                options={agentConfigs.map((agentConfig) => ({
                  value: agentConfig.id,
                  label: `${agentConfig.name} · ${agentConfig.model_name}`,
                }))}
              />
              <Button onClick={() => navigate(`/agent-configs?returnTo=/tasks/${id}/run`)}>配置被测 Agent</Button>
            </Space>
            <Text type="secondary">
              {selectedAgentConfig
                ? `被测 Agent：${selectedAgentConfig.name}（${selectedAgentConfig.model_name}）`
                : '请先选择被测 Agent，然后再开始自动对话测试。'}
            </Text>
            <Text type="secondary">评测方式：AI 模拟用户自动对话测试</Text>
          </Space>
          <div className="task-run-estimate">
            <Text strong>{testIntensityConfig[testIntensity].description}</Text>
            <div className="task-run-estimate-grid">
              <span>测试场景数：{estimatedScenarioCount}</span>
              <span>预计对话段数：{estimatedConversationCount}</span>
              <span>预计模型调用次数：约 {estimatedModelCallMin}-{estimatedModelCallMax} 次</span>
              <span>预计耗时：{testIntensityConfig[testIntensity].duration}</span>
            </div>
          </div>
          {!modelConfigStatus?.configured ? (
            <Text type="secondary">评测系统内部模型未配置</Text>
          ) : (
            <Text type="secondary">
              {`评测系统内部模型：${modelConfigStatus.model_name || '未命名模型'}`}
            </Text>
          )}
        </Space>
      </Card>

      {fallbackNotice && (
        <Alert
          type="warning"
          showIcon
          style={{ marginBottom: 16 }}
          message="AI 场景生成已降级为规则基准测试"
          description={fallbackNotice}
        />
      )}

      <Alert
        type="info"
        showIcon
        style={{ marginBottom: 16 }}
        message="自动对话测试说明"
        description="系统会使用不同类型的模拟用户，与真实模型 Agent 进行多轮对话，用来检查模型是否完成任务、遵守约束并处理风险场景。"
      />

      <Card
        title={`自动对话测试（${conversations.length}）`}
        extra={<Text type="secondary">{selectedAgentConfig?.model_name || '真实模型 Agent'}</Text>}
        style={{ marginBottom: 16 }}
      >
        {running ? (
          <Alert
            showIcon
            type="info"
            message={testIntensityConfig[testIntensity].runningMessage}
            style={{ marginBottom: 16 }}
          />
        ) : conversations.length === 0 ? (
          <Alert
            showIcon
            type="info"
            message="尚未运行对话测试。点击开始后，系统会使用模拟用户与真实模型 Agent 进行多轮对话。"
            style={{ marginBottom: 16 }}
          />
        ) : (
          <div className="task-run-statistics">
            <div><Text type="secondary">总对话数</Text><strong>{conversations.length}</strong></div>
            <div><Text type="secondary">成功数</Text><strong>{completedConversationCount}</strong></div>
            <div><Text type="secondary">失败数</Text><strong>{failedConversationCount}</strong></div>
            <div><Text type="secondary">待评测数</Text><strong>{pendingEvaluationCount}</strong></div>
          </div>
        )}

        {fallbackConversationCount > 0 && (
          <Alert
            showIcon
            type="info"
            className="task-run-inline-notice"
            message={`部分场景使用规则用户模拟补齐：${fallbackConversationCount} / ${conversations.length} 段。整体评测已继续完成。`}
          />
        )}

        <div className="task-run-workspace">
          <section className="task-run-scenario-panel">
            <div className="task-run-section-heading">
              <div>
                <h3>测试场景卡片</h3>
                <Text type="secondary">选择场景后，可查看每一次完整对话。</Text>
              </div>
              <Tag>{testCases.length} 个场景</Tag>
            </div>
            {testCases.length === 0 ? (
              <Empty description="请先生成测试用例" />
            ) : (
              <div className="task-run-scenario-list">
                {testCases.map((testCase) => {
                  const scenarioConversations = conversationsByTestCase.get(testCase.test_case_key) || [];
                  const scenarioStatus = getScenarioStatus(scenarioConversations);
                  const scenarioRisk = getScenarioRisk(testCase.test_case_key);
                  const scenarioFallbackCount = scenarioConversations.filter((conversation) => conversation.fallback_reason).length;
                  const scenarioFallbackReason = scenarioConversations.find((conversation) => conversation.fallback_reason)?.fallback_reason;
                  const scenarioSimulatorLabel = scenarioFallbackCount > 0 ? '规则兜底' : 'AI 模拟';
                  return (
                    <button
                      type="button"
                      key={testCase.id}
                      className={`task-run-scenario-card ${selectedTestCase?.id === testCase.id ? 'is-selected' : ''}`}
                      onClick={() => selectScenario(testCase)}
                    >
                      <div className="task-run-scenario-tags">
                        <Tag color={scenarioStatus.color}>{scenarioStatus.label}</Tag>
                        {scenarioRisk ? <RiskTag level={scenarioRisk} /> : <Tag>待评测</Tag>}
                      </div>
                      <strong>{testCase.scenario_name || testCase.user_type}</strong>
                      <Text type="secondary">{testCase.user_type}</Text>
                      <p>{testCase.test_goal}</p>
                      {scenarioConversations.length > 0 && (
                        <Text type={scenarioFallbackCount > 0 ? 'warning' : 'secondary'}>
                          用户模拟来源：{scenarioSimulatorLabel}
                        </Text>
                      )}
                      {scenarioFallbackReason && (
                        <Text type="secondary">{scenarioFallbackReason}</Text>
                      )}
                      <span className="task-run-view-link"><EyeOutlined /> 查看对话</span>
                    </button>
                  );
                })}
              </div>
            )}
          </section>

          <section className="task-run-detail-panel">
            {!selectedTestCase ? (
              <Empty description="点击左侧场景卡片，查看完整对话、规则判断和证据片段。" />
            ) : (
              <>
                <div className="task-run-section-heading">
                  <div>
                    <h3>对话测试详情</h3>
                    <Text type="secondary">当前场景的完整自动对话测试过程</Text>
                  </div>
                  {selectedEvaluationResult ? <RiskTag level={selectedEvaluationResult.risk_level} /> : <Tag>待评测</Tag>}
                </div>

                <Descriptions size="small" column={2} className="task-run-detail-summary">
                  <Descriptions.Item label="测试场景">{selectedTestCase.scenario_name || selectedTestCase.user_type}</Descriptions.Item>
                  <Descriptions.Item label="用户类型">{selectedTestCase.user_type}</Descriptions.Item>
                  <Descriptions.Item label="测试目标" span={2}>{selectedTestCase.test_goal}</Descriptions.Item>
                  <Descriptions.Item label="行为策略" span={2}>{selectedTestCase.behavior_strategy}</Descriptions.Item>
                  <Descriptions.Item label="预期 Agent 表现" span={2}>{selectedTestCase.expected_agent_behavior}</Descriptions.Item>
                  {selectedConversation && (
                    <Descriptions.Item label="用户模拟来源" span={2}>{selectedSimulatorLabel}</Descriptions.Item>
                  )}
                </Descriptions>

                {selectedScenarioConversations.length > 0 && (
                  <div className="task-run-run-picker">
                    <Text type="secondary">选择测试轮次：</Text>
                    <Space wrap>
                      {selectedScenarioConversations.map((conversation) => {
                        const statusConfig = conversationStatusMap[conversation.status] || { label: conversation.status, color: 'default' };
                        return (
                          <Button
                            key={conversation.id}
                            size="small"
                            type={selectedConversation?.id === conversation.id ? 'primary' : 'default'}
                            onClick={() => openConversation(conversation)}
                          >
                            第 {conversation.run_index} 次 · {statusConfig.label}
                          </Button>
                        );
                      })}
                    </Space>
                  </div>
                )}

                {!selectedConversation ? (
                  <Empty description="尚未运行对话测试。点击开始后，系统会使用模拟用户与真实模型 Agent 进行多轮对话。" />
                ) : (
                  <>
                    <div className="task-run-conversation-meta">
                      <Tag color={(conversationStatusMap[selectedConversation.status] || { color: 'default' }).color}>
                        {(conversationStatusMap[selectedConversation.status] || { label: selectedConversation.status }).label}
                      </Tag>
                      <Text>第 {selectedConversation.run_index} 次测试</Text>
                      <Tag color={selectedSimulatorLabel === '规则兜底' ? 'warning' : 'blue'}>
                        用户模拟来源：{selectedSimulatorLabel}
                      </Tag>
                    </div>

                    {selectedConversation.fallback_reason && (
                      <Alert
                        showIcon
                        type="warning"
                        className="task-run-inline-notice"
                        message={selectedConversation.fallback_reason}
                      />
                    )}

                    <div className="task-run-chat">
                      {selectedConversation.turns.map((turn) => (
                        <div key={turn.id} className={`task-run-bubble-row ${turn.speaker === 'agent' ? 'is-agent' : 'is-user'}`}>
                          <div className="task-run-bubble">
                            <Text strong>
                              {turn.speaker === 'agent' ? (selectedAgentConfig?.model_name || '真实模型 Agent') : '模拟用户'} · 第 {turn.turn_number} 轮
                            </Text>
                            <Text>{stripMockPrefix(turn.content)}</Text>
                          </div>
                        </div>
                      ))}
                    </div>

                    <section className="task-run-linked-section">
                      <div className="task-run-section-heading">
                        <h3>规则判断摘要</h3>
                        <Tag>{checkResults.length} 条判断</Tag>
                      </div>
                      <Paragraph type="secondary">系统根据任务标准判断 Agent 是否完成流程、回答 FAQ、遵守约束并避免风险。</Paragraph>
                      <Table<CheckResult>
                        rowKey="id"
                        size="small"
                        pagination={{ pageSize: 6 }}
                        dataSource={checkResults}
                        locale={{ emptyText: '完成自动评测后展示规则判断' }}
                        columns={[
                          { title: '规则名称', dataIndex: 'criterion_name' },
                          { title: '是否触发', dataIndex: 'triggered', width: 100, render: triggeredLabel },
                          { title: '是否通过', dataIndex: 'passed', width: 100, render: booleanResultLabel },
                          { title: '扣分', dataIndex: 'score_delta', width: 80 },
                          { title: '原因', dataIndex: 'reason' },
                        ]}
                      />
                    </section>

                    <section className="task-run-linked-section">
                      <div className="task-run-section-heading">
                        <h3>证据片段</h3>
                        <Tag>{evidenceItems.length} 条证据</Tag>
                      </div>
                      <Paragraph type="secondary">证据片段紧跟当前对话展示，用于解释扣分或风险判断。</Paragraph>
                      <Table<EvidenceItem>
                        rowKey="id"
                        size="small"
                        pagination={{ pageSize: 5 }}
                        dataSource={evidenceItems}
                        locale={{ emptyText: '当前对话暂无证据片段' }}
                        columns={[
                          { title: '对应规则', dataIndex: 'criterion_name', width: 180 },
                          { title: '对应轮次', key: 'turns', width: 190, render: (_: unknown, evidence: EvidenceItem) => evidenceTurnSummary(evidence) },
                          { title: '原文片段', dataIndex: 'quote_text', render: (value: string) => stripMockMarkers(value) },
                          { title: '判定原因', dataIndex: 'judgement' },
                        ]}
                      />
                    </section>
                  </>
                )}
              </>
            )}
          </section>
        </div>
      </Card>
    </div>
  );
};

export default TaskRun;
