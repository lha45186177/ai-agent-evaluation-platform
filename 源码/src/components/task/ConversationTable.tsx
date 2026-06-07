import React from 'react';
import { Table, Tag, Typography } from 'antd';
import { Conversation } from '../../types/conversation';
import StatusTag from '../common/StatusTag';
import RiskTag from '../common/RiskTag';
import { formatScore } from '../../utils/format';

const { Text } = Typography;

interface ConversationTableProps {
  conversations: Conversation[];
  selectedId?: string;
  onSelect: (id: string) => void;
}

const ConversationTable: React.FC<ConversationTableProps> = ({ conversations, selectedId, onSelect }) => {
  const columns = [
    {
      title: '对话ID',
      dataIndex: 'id',
      key: 'id',
      width: 120,
      render: (id: string) => <Text code style={{ fontSize: 12 }}>{id}</Text>,
    },
    {
      title: '测试用例',
      dataIndex: 'test_case_name',
      key: 'test_case_name',
      width: 160,
      render: (name: string) => <Tag color="blue">{name}</Tag>,
    },
    {
      title: '用户类型',
      dataIndex: 'user_type',
      key: 'user_type',
      width: 120,
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 90,
      render: (status: string) => <StatusTag status={status as any} />,
    },
    {
      title: '得分',
      key: 'score',
      width: 100,
      render: (_: any, record: Conversation) => (
        <Text strong style={{ color: record.total_score === 0 ? '#f5222d' : '#1677ff' }}>
          {formatScore(record.total_score, record.max_score)}
        </Text>
      ),
    },
    {
      title: '风险等级',
      dataIndex: 'risk_level',
      key: 'risk_level',
      width: 100,
      render: (level: any) => <RiskTag level={level} />,
    },
  ];

  return (
    <Table
      columns={columns}
      dataSource={conversations}
      rowKey="id"
      size="small"
      pagination={false}
      scroll={{ y: 'calc(100vh - 420px)' }}
      onRow={(record) => ({
        onClick: () => onSelect(record.id),
        style: {
          cursor: 'pointer',
          background: record.id === selectedId ? '#e6f4ff' : undefined,
        },
      })}
    />
  );
};

export default ConversationTable;
