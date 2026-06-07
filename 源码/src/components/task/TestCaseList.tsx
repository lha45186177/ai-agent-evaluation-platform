import React from 'react';
import { Table, Tag, Typography } from 'antd';
import { TestCase } from '../../types/testCase';

const { Text } = Typography;

interface TestCaseListProps {
  testCases: TestCase[];
}

const TestCaseList: React.FC<TestCaseListProps> = ({ testCases }) => {
  const columns = [
    {
      title: '用例ID',
      dataIndex: 'test_case_key',
      key: 'key',
      width: 100,
      render: (key: string) => <Tag>{key}</Tag>,
    },
    {
      title: '用户类型',
      dataIndex: 'user_type',
      key: 'user_type',
      width: 140,
    },
    {
      title: '用户画像',
      dataIndex: 'user_profile',
      key: 'user_profile',
      ellipsis: true,
    },
    {
      title: '行为策略',
      dataIndex: 'behavior_script',
      key: 'behavior_script',
      ellipsis: true,
    },
    {
      title: '目标规则',
      dataIndex: 'target_criteria_ids',
      key: 'target_criteria_ids',
      width: 160,
      render: (ids: string[]) => (
        <span>
          {ids.map((id) => (
            <Tag key={id} color="blue" style={{ marginBottom: 2 }}>{id}</Tag>
          ))}
        </span>
      ),
    },
    {
      title: '对话数',
      dataIndex: 'conversation_count',
      key: 'conversation_count',
      width: 80,
      align: 'center' as const,
    },
  ];

  return (
    <Table
      columns={columns}
      dataSource={testCases}
      rowKey="id"
      size="small"
      pagination={false}
    />
  );
};

export default TestCaseList;
