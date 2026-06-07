import React from 'react';
import { Card, Collapse, Descriptions, Tag, Typography } from 'antd';
import { TaskSpec } from '../../types/taskSpec';
import { severityMap } from '../../utils/statusMap';

const { Paragraph, Text } = Typography;

interface TaskSpecPanelProps {
  taskSpec: TaskSpec;
}

const InlineSpace: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>{children}</span>
);

const itemStyle: React.CSSProperties = {
  marginBottom: 8,
  padding: '8px 12px',
  background: '#fafafa',
  borderRadius: 6,
};

const TaskSpecPanel: React.FC<TaskSpecPanelProps> = ({ taskSpec }) => {
  const items = [
    {
      key: 'flow',
      label: `流程要求（${taskSpec.flow_nodes.length}项）`,
      children: taskSpec.flow_nodes.map((node) => (
        <div key={node.id} style={itemStyle}>
          <InlineSpace>
            <Text strong>{node.name}</Text>
            <Tag color={node.required ? 'green' : 'default'}>{node.required ? '必需' : '可选'}</Tag>
          </InlineSpace>
          <div style={{ marginTop: 4 }}><Text type="secondary">{node.pass_condition}</Text></div>
        </div>
      )),
    },
    {
      key: 'knowledge',
      label: `知识点 / FAQ（${taskSpec.knowledge_points.length}项）`,
      children: taskSpec.knowledge_points.map((point) => (
        <div key={point.id} style={itemStyle}>
          <Text strong>{point.name}</Text>
          <div style={{ marginTop: 4 }}><Text type="secondary">触发场景：{point.trigger}</Text></div>
          <div style={{ marginTop: 4 }}><Text type="secondary">预期回答：{point.expected_answer}</Text></div>
        </div>
      )),
    },
    {
      key: 'constraints',
      label: `话术约束（${taskSpec.constraints.length}项）`,
      children: taskSpec.constraints.map((constraint) => (
        <div key={constraint.id} style={itemStyle}>
          <InlineSpace>
            <Text strong>{constraint.name}</Text>
            <Tag color={severityMap[constraint.severity]?.color || 'default'}>
              {severityMap[constraint.severity]?.label || constraint.severity}
            </Tag>
          </InlineSpace>
          <div style={{ marginTop: 4 }}><Text type="secondary">{constraint.rule}</Text></div>
        </div>
      )),
    },
    {
      key: 'fatal',
      label: `高风险规则（${taskSpec.fatal_rules.length}项）`,
      children: taskSpec.fatal_rules.map((rule) => (
        <div key={rule.id} style={{ ...itemStyle, background: '#fff2f0', border: '1px solid #ffccc7' }}>
          <Text strong type="danger">{rule.name}</Text>
          <div style={{ marginTop: 4 }}><Text type="secondary">{rule.pass_condition}</Text></div>
        </div>
      )),
    },
    {
      key: 'ending',
      label: `结束条件（${taskSpec.ending_conditions.length}项）`,
      children: taskSpec.ending_conditions.map((condition) => (
        <div key={condition} style={itemStyle}><Text>{condition}</Text></div>
      )),
    },
  ];

  return (
    <Card title="评测标准" size="small" style={{ marginBottom: 16 }}>
      <Paragraph type="secondary">
        系统会把任务指令拆解为角色、目标、流程、知识点、约束和风险规则，用于后续自动评测。
      </Paragraph>
      <Descriptions column={2} size="small" style={{ marginBottom: 16 }}>
        <Descriptions.Item label="Agent 角色">{taskSpec.role}</Descriptions.Item>
        <Descriptions.Item label="任务目标">{taskSpec.goal}</Descriptions.Item>
      </Descriptions>
      <Collapse items={items} defaultActiveKey={['flow', 'fatal']} />
    </Card>
  );
};

export default TaskSpecPanel;
