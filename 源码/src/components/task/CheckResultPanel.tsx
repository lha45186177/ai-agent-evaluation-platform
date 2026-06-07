import React from 'react';
import { Card, Table, Tag, Typography, Space } from 'antd';
import { CheckResult } from '../../types/conversation';
import { severityMap } from '../../utils/statusMap';

const { Text } = Typography;

interface CheckResultPanelProps {
  checkResults: CheckResult[];
}

const CheckResultPanel: React.FC<CheckResultPanelProps> = ({ checkResults }) => {
  const columns = [
    {
      title: '规则',
      dataIndex: 'criterion_name',
      key: 'name',
      render: (name: string, record: CheckResult) => (
        <Space>
          <Tag color="blue">{record.criterion_key}</Tag>
          <Text>{name}</Text>
        </Space>
      ),
    },
    {
      title: '结果',
      dataIndex: 'passed',
      key: 'passed',
      width: 80,
      render: (passed: boolean) => (
        passed ? <Tag color="success">通过</Tag> : <Tag color="error">未通过</Tag>
      ),
    },
    {
      title: '得分变化',
      dataIndex: 'score_delta',
      key: 'score_delta',
      width: 90,
      render: (delta: number) => (
        <Text strong style={{ color: delta < 0 ? '#f5222d' : '#52c41a' }}>
          {delta > 0 ? '+' : ''}{delta}
        </Text>
      ),
    },
    {
      title: '严重程度',
      dataIndex: 'severity',
      key: 'severity',
      width: 80,
      render: (severity: string) => {
        const config = severityMap[severity];
        return <Tag color={config?.color || 'default'}>{config?.label || severity}</Tag>;
      },
    },
    {
      title: '原因',
      dataIndex: 'reason',
      key: 'reason',
      ellipsis: true,
    },
    {
      title: '证据轮次',
      dataIndex: 'evidence_turn_ids',
      key: 'evidence',
      width: 140,
      render: (ids: string[]) => (
        <span>
          {ids.map((id) => {
            const turnNum = id.split('-').pop();
            return <Tag key={id} style={{ marginBottom: 2 }}>Turn {turnNum}</Tag>;
          })}
        </span>
      ),
    },
  ];

  return (
    <Table
      columns={columns}
      dataSource={checkResults}
      rowKey="id"
      size="small"
      pagination={false}
    />
  );
};

export default CheckResultPanel;
