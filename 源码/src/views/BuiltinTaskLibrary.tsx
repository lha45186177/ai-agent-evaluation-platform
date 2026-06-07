import React from 'react';
import { Card, Table, Tag, Button, Typography, Space } from 'antd';
import { useNavigate } from 'react-router-dom';
import { PlusOutlined, EyeOutlined } from '@ant-design/icons';
import PageHeader from '../components/common/PageHeader';
import { mockBuiltinTasks } from '../mock/builtinTasks';

const { Text } = Typography;

const BuiltinTaskLibrary: React.FC = () => {
  const navigate = useNavigate();

  const columns = [
    {
      title: '任务名称',
      dataIndex: 'name',
      key: 'name',
      width: 240,
      render: (name: string) => <Text strong>{name}</Text>,
    },
    {
      title: '任务描述',
      dataIndex: 'description',
      key: 'description',
      ellipsis: true,
    },
    {
      title: '任务目标',
      dataIndex: 'goal',
      key: 'goal',
      ellipsis: true,
      width: 240,
    },
    {
      title: '适用场景',
      dataIndex: 'scenario',
      key: 'scenario',
      width: 180,
      render: (s: string) => <Tag color="blue">{s}</Tag>,
    },
    {
      title: 'TaskSpec 版本',
      dataIndex: 'task_spec_version',
      key: 'version',
      width: 120,
      render: (v: string) => <Tag>{v}</Tag>,
    },
    {
      title: '预设用例数',
      dataIndex: 'test_case_count',
      key: 'tc_count',
      width: 100,
      align: 'center' as const,
    },
    {
      title: '操作',
      key: 'action',
      width: 200,
      render: (_: any, record: any) => (
        <Space size={4}>
          <Button size="small" icon={<EyeOutlined />}>查看详情</Button>
          <Button
            size="small"
            type="primary"
            icon={<PlusOutlined />}
            onClick={() => navigate(`/tasks/new?builtin_key=${record.key}`)}
          >
            创建任务
          </Button>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <PageHeader
        title="内置任务库"
        subtitle="系统预置的外呼任务模板，可直接用于创建评测任务"
      />

      <Card style={{ marginBottom: 16 }}>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
          {mockBuiltinTasks.map((task) => (
            <Card key={task.id} size="small" hoverable>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 8 }}>
                <Text strong style={{ fontSize: 15 }}>{task.name}</Text>
                <Tag>{task.task_spec_version}</Tag>
              </div>
              <Text type="secondary" style={{ fontSize: 13, display: 'block', marginBottom: 12 }}>
                {task.description}
              </Text>
              <Space size={16}>
                <Text type="secondary" style={{ fontSize: 12 }}>流程节点: <Text strong>{task.flow_node_count}</Text></Text>
                <Text type="secondary" style={{ fontSize: 12 }}>FAQ: <Text strong>{task.faq_count}</Text></Text>
                <Text type="secondary" style={{ fontSize: 12 }}>约束: <Text strong>{task.constraint_count}</Text></Text>
                <Text type="secondary" style={{ fontSize: 12 }}>红线: <Text strong style={{ color: '#f5222d' }}>{task.fatal_rule_count}</Text></Text>
                <Text type="secondary" style={{ fontSize: 12 }}>测试用例: <Text strong>{task.test_case_count}</Text></Text>
              </Space>
              <div style={{ marginTop: 12 }}>
                <Button
                  type="primary"
                  size="small"
                  icon={<PlusOutlined />}
                  onClick={() => navigate(`/tasks/new?builtin_key=${task.key}`)}
                >
                  基于此模板创建任务
                </Button>
              </div>
            </Card>
          ))}
        </div>
      </Card>

      <Card>
        <Table columns={columns} dataSource={mockBuiltinTasks} rowKey="id" size="small" pagination={false} />
      </Card>
    </div>
  );
};

export default BuiltinTaskLibrary;
