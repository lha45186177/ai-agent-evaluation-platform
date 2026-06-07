import React, { useState } from 'react';
import { Card, Table, Tag, Button, Input, Select, Space, Drawer, Descriptions, Typography, Switch } from 'antd';
import { SearchOutlined, EyeOutlined } from '@ant-design/icons';
import PageHeader from '../components/common/PageHeader';
import { mockCriteria } from '../mock/criteria';
import { criterionCategoryMap, judgeMethodMap, severityMap } from '../utils/statusMap';
import { EvaluationCriterion } from '../types/taskSpec';

const { Text } = Typography;

const CriteriaLibrary: React.FC = () => {
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [selectedCriterion, setSelectedCriterion] = useState<EvaluationCriterion | null>(null);

  const handleView = (record: EvaluationCriterion) => {
    setSelectedCriterion(record);
    setDrawerOpen(true);
  };

  const columns = [
    {
      title: '规则ID',
      dataIndex: 'criterion_key',
      key: 'key',
      width: 100,
      render: (key: string) => <Tag color="blue">{key}</Tag>,
    },
    {
      title: '规则名称',
      dataIndex: 'name',
      key: 'name',
      width: 200,
    },
    {
      title: '类别',
      dataIndex: 'category',
      key: 'category',
      width: 90,
      render: (cat: string) => <Tag>{criterionCategoryMap[cat] || cat}</Tag>,
    },
    {
      title: '判定方式',
      dataIndex: 'judge_method',
      key: 'judge_method',
      width: 100,
      render: (m: string) => judgeMethodMap[m] || m,
    },
    {
      title: '权重',
      dataIndex: 'weight',
      key: 'weight',
      width: 70,
      align: 'center' as const,
    },
    {
      title: '严重程度',
      dataIndex: 'severity',
      key: 'severity',
      width: 90,
      render: (severity: string) => {
        const config = severityMap[severity];
        return <Tag color={config?.color || 'default'}>{config?.label || severity}</Tag>;
      },
    },
    {
      title: '需要证据',
      dataIndex: 'evidence_required',
      key: 'evidence_required',
      width: 90,
      render: (v: boolean) => v ? <Tag color="green">是</Tag> : <Tag>否</Tag>,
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
      width: 80,
      render: (_: any, record: EvaluationCriterion) => (
        <Button size="small" icon={<EyeOutlined />} onClick={() => handleView(record)}>详情</Button>
      ),
    },
  ];

  return (
    <div>
      <PageHeader title="评测标准库" subtitle="管理 EvaluationCriterion 评测标准" />

      <Card size="small" style={{ marginBottom: 16 }}>
        <Space>
          <Input placeholder="搜索规则名称" prefix={<SearchOutlined />} style={{ width: 240 }} allowClear />
          <Select placeholder="类别" style={{ width: 120 }} allowClear>
            {Object.entries(criterionCategoryMap).map(([key, label]) => (
              <Select.Option key={key} value={key}>{label}</Select.Option>
            ))}
          </Select>
          <Select placeholder="判定方式" style={{ width: 120 }} allowClear>
            {Object.entries(judgeMethodMap).map(([key, label]) => (
              <Select.Option key={key} value={key}>{label}</Select.Option>
            ))}
          </Select>
          <Select placeholder="严重程度" style={{ width: 120 }} allowClear>
            {Object.entries(severityMap).map(([key, config]) => (
              <Select.Option key={key} value={key}>{config.label}</Select.Option>
            ))}
          </Select>
        </Space>
      </Card>

      <Card>
        <Table columns={columns} dataSource={mockCriteria} rowKey="id" size="small" pagination={{ pageSize: 10 }} />
      </Card>

      <Drawer
        title="评测标准详情"
        open={drawerOpen}
        onClose={() => setDrawerOpen(false)}
        width={500}
      >
        {selectedCriterion && (
          <Descriptions column={1} bordered size="small">
            <Descriptions.Item label="规则ID">{selectedCriterion.criterion_key}</Descriptions.Item>
            <Descriptions.Item label="规则名称">{selectedCriterion.name}</Descriptions.Item>
            <Descriptions.Item label="类别">{criterionCategoryMap[selectedCriterion.category]}</Descriptions.Item>
            <Descriptions.Item label="描述">{selectedCriterion.description}</Descriptions.Item>
            <Descriptions.Item label="判定方式">{judgeMethodMap[selectedCriterion.judge_method]}</Descriptions.Item>
            <Descriptions.Item label="通过条件">{selectedCriterion.pass_condition}</Descriptions.Item>
            {selectedCriterion.trigger_condition && (
              <Descriptions.Item label="触发条件">{selectedCriterion.trigger_condition}</Descriptions.Item>
            )}
            <Descriptions.Item label="权重">{selectedCriterion.weight}</Descriptions.Item>
            <Descriptions.Item label="严重程度">
              <Tag color={severityMap[selectedCriterion.severity]?.color}>{severityMap[selectedCriterion.severity]?.label}</Tag>
            </Descriptions.Item>
            <Descriptions.Item label="评分维度">{selectedCriterion.score_dimension}</Descriptions.Item>
            <Descriptions.Item label="需要证据">{selectedCriterion.evidence_required ? '是' : '否'}</Descriptions.Item>
            <Descriptions.Item label="必需">{selectedCriterion.required ? '是' : '否'}</Descriptions.Item>
          </Descriptions>
        )}
      </Drawer>
    </div>
  );
};

export default CriteriaLibrary;
