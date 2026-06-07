import React from 'react';
import { Card, Table, Tag, Button, Space, Switch, Typography, Badge, message } from 'antd';
import { CheckCircleOutlined, CloseCircleOutlined, ApiOutlined } from '@ant-design/icons';
import PageHeader from '../components/common/PageHeader';
import { mockModels, ModelConfig } from '../mock/models';

const { Text } = Typography;

const ModelConfigPage: React.FC = () => {
  const defaultModels = mockModels.filter((m) => m.is_default);
  const optionalModels = mockModels.filter((m) => !m.is_default);

  const handleTestConnection = (model: ModelConfig) => {
    message.success(`${model.name} 连接测试成功`);
  };

  const baseColumns = [
    {
      title: '模型名称',
      dataIndex: 'name',
      key: 'name',
      width: 180,
      render: (name: string, record: ModelConfig) => (
        <Space>
          <Text strong>{name}</Text>
          {record.is_default && <Tag color="blue">默认</Tag>}
        </Space>
      ),
    },
    {
      title: '端点地址',
      dataIndex: 'endpoint_url',
      key: 'endpoint_url',
      ellipsis: true,
    },
    {
      title: '模型',
      dataIndex: 'model_name',
      key: 'model_name',
      width: 180,
    },
    {
      title: 'Prompt 版本',
      dataIndex: 'prompt_version',
      key: 'prompt_version',
      width: 100,
      render: (v: string) => <Tag>{v}</Tag>,
    },
    {
      title: '最大轮次',
      dataIndex: 'max_turns',
      key: 'max_turns',
      width: 90,
      align: 'center' as const,
    },
    {
      title: '超时(秒)',
      dataIndex: 'timeout_seconds',
      key: 'timeout_seconds',
      width: 90,
      align: 'center' as const,
    },
    {
      title: '连接状态',
      dataIndex: 'status',
      key: 'status',
      width: 100,
      render: (status: string) => {
        const map: Record<string, { color: string; icon: React.ReactNode; label: string }> = {
          connected: { color: 'success', icon: <CheckCircleOutlined />, label: '已连接' },
          disconnected: { color: 'default', icon: <CloseCircleOutlined />, label: '未连接' },
          error: { color: 'error', icon: <CloseCircleOutlined />, label: '异常' },
        };
        const config = map[status] || map.disconnected;
        return <Badge status={config.color as any} text={config.label} />;
      },
    },
    {
      title: '启用',
      dataIndex: 'enabled',
      key: 'enabled',
      width: 70,
      render: (v: boolean) => <Switch size="small" checked={v} />,
    },
    {
      title: '操作',
      key: 'action',
      width: 120,
      render: (_: any, record: ModelConfig) => (
        <Button size="small" icon={<ApiOutlined />} onClick={() => handleTestConnection(record)}>
          测试连接
        </Button>
      ),
    },
  ];

  return (
    <div>
      <PageHeader title="模型配置" subtitle="管理待测模型接口配置" />

      <Card title="默认模型配置" style={{ marginBottom: 16 }}>
        <Table columns={baseColumns} dataSource={defaultModels} rowKey="id" size="small" pagination={false} />
      </Card>

      <Card title="可选模型接口配置">
        <Table columns={baseColumns} dataSource={optionalModels} rowKey="id" size="small" pagination={false} />
      </Card>
    </div>
  );
};

export default ModelConfigPage;
