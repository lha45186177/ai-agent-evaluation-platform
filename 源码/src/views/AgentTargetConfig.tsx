import React, { useEffect, useState } from 'react';
import { Button, Card, Form, Input, InputNumber, Modal, Space, Switch, Table, Tag, Typography, message } from 'antd';
import {
  ApiOutlined,
  DeleteOutlined,
  EditOutlined,
  LeftOutlined,
  PlusOutlined,
  SafetyOutlined,
  StopOutlined,
  UndoOutlined,
} from '@ant-design/icons';
import { useNavigate, useSearchParams } from 'react-router-dom';
import PageHeader from '../components/common/PageHeader';
import { taskApi } from '../api/taskApi';
import { AgentConfig, AgentConfigPayload } from '../types/agent';
import { getFriendlyApiErrorMessage } from '../utils/presentation';

const { Paragraph, Text } = Typography;

const AGENT_CONFIG_IN_USE = 'AGENT_CONFIG_IN_USE';
const defaultSystemPrompt = '你是被测外呼 Agent，请严格按照当前任务指令进行多轮外呼对话，只输出坐席下一句回复。';

const AgentTargetConfig: React.FC = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [form] = Form.useForm<AgentConfigPayload>();
  const [editForm] = Form.useForm<Partial<AgentConfigPayload>>();
  const [agents, setAgents] = useState<AgentConfig[]>([]);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [editingAgent, setEditingAgent] = useState<AgentConfig | null>(null);
  const [showArchivedAgents, setShowArchivedAgents] = useState(false);
  const [testingId, setTestingId] = useState<string>();
  const requestedReturnTo = searchParams.get('returnTo');
  const returnTo = requestedReturnTo?.startsWith('/tasks/') ? requestedReturnTo : undefined;

  const loadAgents = async () => {
    setLoading(true);
    try {
      setAgents(await taskApi.getAgentConfigs({ includeArchived: showArchivedAgents }));
    } catch (error) {
      message.error(getFriendlyApiErrorMessage(error, '无法加载被测 Agent 配置'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAgents();
  }, [showArchivedAgents]);

  const resetCreateForm = () => {
    form.resetFields();
    form.setFieldsValue({
      provider: 'openai_compatible',
      temperature: 0.2,
      timeout_seconds: 30,
      system_prompt: defaultSystemPrompt,
    });
  };

  const createAgent = async (values: AgentConfigPayload) => {
    setSaving(true);
    try {
      await taskApi.createAgentConfig({ ...values, provider: 'openai_compatible' });
      message.success('被测 Agent 已创建');
      resetCreateForm();
      await loadAgents();
    } catch (error) {
      message.error(getFriendlyApiErrorMessage(error, '创建被测 Agent 失败'));
    } finally {
      setSaving(false);
    }
  };

  const openEdit = (agent: AgentConfig) => {
    setEditingAgent(agent);
    editForm.setFieldsValue({
      name: agent.name,
      provider: 'openai_compatible',
      base_url: agent.base_url,
      model_name: agent.model_name,
      api_key: undefined,
      system_prompt: agent.system_prompt,
      temperature: agent.temperature,
      timeout_seconds: agent.timeout_seconds,
    });
  };

  const saveEdit = async (values: Partial<AgentConfigPayload>) => {
    if (!editingAgent) return;
    setSaving(true);
    try {
      const payload: Partial<AgentConfigPayload> = {
        ...values,
        provider: 'openai_compatible',
      };
      if (!values.api_key?.trim()) {
        delete payload.api_key;
      }
      await taskApi.updateAgentConfig(editingAgent.id, payload);
      message.success('被测 Agent 已更新');
      setEditingAgent(null);
      editForm.resetFields();
      await loadAgents();
    } catch (error) {
      message.error(getFriendlyApiErrorMessage(error, '更新被测 Agent 失败'));
    } finally {
      setSaving(false);
    }
  };

  const testConnection = async (agent: AgentConfig) => {
    setTestingId(agent.id);
    try {
      const result = await taskApi.testAgentConfig(agent.id);
      message.success(result.message || `${agent.name} 测试连接成功`);
    } catch (error) {
      message.error(getFriendlyApiErrorMessage(error, '被测 Agent 测试连接失败'));
    } finally {
      setTestingId(undefined);
    }
  };

  const archiveAgentConfig = (agent: AgentConfig) => {
    Modal.confirm({
      title: '停用被测 Agent',
      content: '停用后，该 Agent 将不会出现在新的评测执行选择中，但历史评测记录不会删除。',
      okText: '停用',
      okButtonProps: { danger: true },
      cancelText: '取消',
      onOk: async () => {
        await taskApi.archiveAgentConfig(agent.id);
        message.success('被测 Agent 已停用');
        await loadAgents();
      },
    });
  };

  const unarchiveAgentConfig = async (agent: AgentConfig) => {
    await taskApi.unarchiveAgentConfig(agent.id);
    message.success('被测 Agent 已恢复');
    await loadAgents();
  };

  const deleteAgentConfig = (agent: AgentConfig) => {
    Modal.confirm({
      title: '删除被测 Agent',
      content: '删除后无法恢复。仅未被历史评测使用过的 Agent 可以删除。',
      okText: '删除',
      okButtonProps: { danger: true },
      cancelText: '取消',
      onOk: async () => {
        try {
          await taskApi.deleteAgentConfig(agent.id);
          message.success('被测 Agent 已删除');
          await loadAgents();
        } catch (error) {
          const apiCode = (error as { response?: { data?: { error?: { code?: string } } } }).response?.data?.error?.code;
          message.error(
            apiCode === AGENT_CONFIG_IN_USE
              ? '该 Agent 已被历史评测使用，不能删除。你可以停用它，避免后续误选。'
              : getFriendlyApiErrorMessage(error, '删除被测 Agent 失败'),
          );
        }
      },
    });
  };

  const agentFormFields = (apiKeyRequired: boolean) => (
    <>
      <Form.Item name="provider" hidden>
        <Input />
      </Form.Item>
      <Form.Item label="名称" name="name" rules={[{ required: true, message: '请输入名称' }]}>
        <Input placeholder="例如：DeepSeek 外呼 Agent" />
      </Form.Item>
      <Form.Item label="Base URL" name="base_url" rules={[{ required: true, message: '请输入 Base URL' }]}>
        <Input placeholder="https://api.deepseek.com" />
      </Form.Item>
      <Form.Item label="Model Name" name="model_name" rules={[{ required: true, message: '请输入 Model Name' }]}>
        <Input placeholder="deepseek-v4-flash" />
      </Form.Item>
      <Form.Item
        label="API Key"
        name="api_key"
        extra={apiKeyRequired ? undefined : '留空则保留原密钥，填写则更新密钥。'}
        rules={apiKeyRequired ? [{ required: true, message: '请输入 API Key' }] : []}
      >
        <Input.Password placeholder={apiKeyRequired ? '只提交到后端保存，不在页面回显明文' : '留空则保留原密钥，填写则更新密钥。'} autoComplete="new-password" />
      </Form.Item>
      <Form.Item label="System Prompt" name="system_prompt" rules={[{ required: true, message: '请输入 System Prompt' }]}>
        <Input.TextArea rows={4} />
      </Form.Item>
      <Space size={16} align="start">
        <Form.Item label="Temperature" name="temperature" rules={[{ required: true }]}>
          <InputNumber min={0} max={2} step={0.1} />
        </Form.Item>
        <Form.Item label="Timeout Seconds" name="timeout_seconds" rules={[{ required: true }]}>
          <InputNumber min={1} max={600} />
        </Form.Item>
      </Space>
    </>
  );

  return (
    <div>
      <PageHeader
        title="被测 Agent 配置"
        subtitle="创建和维护用于接受自动对话测试的目标 Agent。评测系统内部模型仍由后端环境变量管理。"
        extra={returnTo ? (
          <Button icon={<LeftOutlined />} onClick={() => navigate(returnTo)}>
            返回评测任务
          </Button>
        ) : undefined}
      />

      <Card title="新增被测 Agent" size="small" style={{ marginBottom: 16 }}>
        <Paragraph type="secondary">
          API Key 不会在页面回显明文，也不会出现在连接测试响应、报告或错误提示中。
        </Paragraph>
        <Form<AgentConfigPayload>
          form={form}
          layout="vertical"
          initialValues={{
            provider: 'openai_compatible',
            temperature: 0.2,
            timeout_seconds: 30,
            system_prompt: defaultSystemPrompt,
          }}
          onFinish={createAgent}
        >
          {agentFormFields(true)}
          <Form.Item>
            <Button type="primary" icon={<PlusOutlined />} loading={saving} htmlType="submit">
              创建被测 Agent
            </Button>
          </Form.Item>
        </Form>
      </Card>

      <Card
        title="已配置被测 Agent"
        size="small"
        extra={(
          <Space>
            <Text type="secondary">显示已停用 Agent</Text>
            <Switch checked={showArchivedAgents} onChange={setShowArchivedAgents} />
          </Space>
        )}
      >
        <Table<AgentConfig>
          rowKey="id"
          loading={loading}
          dataSource={agents}
          pagination={false}
          columns={[
            {
              title: '被测 Agent',
              dataIndex: 'name',
              render: (name: string, record) => (
                <Space direction="vertical" size={0}>
                  <Space>
                    <Text strong>{name}</Text>
                    {record.archived_at ? <Tag color="default">已停用</Tag> : <Tag color="green">可用</Tag>}
                  </Space>
                  <Text type="secondary">{record.model_name}</Text>
                </Space>
              ),
            },
            { title: 'Base URL', dataIndex: 'base_url', ellipsis: true },
            { title: 'Provider', dataIndex: 'provider', render: () => <Tag>OpenAI-compatible</Tag> },
            {
              title: '密钥状态',
              dataIndex: 'api_key_configured',
              render: (configured: boolean) => (
                <Tag icon={<SafetyOutlined />} color={configured ? 'green' : 'default'}>
                  {configured ? '已保存' : '未配置'}
                </Tag>
              ),
            },
            { title: 'Temperature', dataIndex: 'temperature', width: 120 },
            { title: 'Timeout', dataIndex: 'timeout_seconds', width: 110, render: (value: number) => `${value}s` },
            {
              title: '操作',
              key: 'action',
              width: 300,
              render: (_: unknown, record) => (
                <Space wrap>
                  <Button size="small" icon={<EditOutlined />} onClick={() => openEdit(record)}>
                    编辑
                  </Button>
                  <Button
                    size="small"
                    icon={<ApiOutlined />}
                    loading={testingId === record.id}
                    disabled={Boolean(record.archived_at)}
                    onClick={() => testConnection(record)}
                  >
                    测试连接
                  </Button>
                  {record.archived_at ? (
                    <Button size="small" icon={<UndoOutlined />} onClick={() => unarchiveAgentConfig(record)}>
                      恢复
                    </Button>
                  ) : (
                    <Button size="small" danger icon={<StopOutlined />} onClick={() => archiveAgentConfig(record)}>
                      停用
                    </Button>
                  )}
                  {!record.used_in_history && (
                    <Button size="small" danger icon={<DeleteOutlined />} onClick={() => deleteAgentConfig(record)}>
                      删除
                    </Button>
                  )}
                </Space>
              ),
            },
          ]}
        />
      </Card>

      <Modal
        title="编辑被测 Agent"
        open={Boolean(editingAgent)}
        okText="保存"
        cancelText="取消"
        confirmLoading={saving}
        onCancel={() => {
          setEditingAgent(null);
          editForm.resetFields();
        }}
        onOk={() => editForm.submit()}
      >
        <Form<Partial<AgentConfigPayload>> form={editForm} layout="vertical" onFinish={saveEdit}>
          {agentFormFields(false)}
        </Form>
      </Modal>
    </div>
  );
};

export default AgentTargetConfig;
