import React from 'react';
import { Tabs, Typography, Tag, Descriptions, Card, Empty } from 'antd';
import { Conversation, ConversationTurn } from '../../types/conversation';
import RiskTag from '../common/RiskTag';
import CheckResultPanel from './CheckResultPanel';
import EvidenceList from './EvidenceList';

const { Text, Paragraph } = Typography;

interface ConversationDetailProps {
  conversation: Conversation | null;
}

const ConversationDetail: React.FC<ConversationDetailProps> = ({ conversation }) => {
  if (!conversation) {
    return (
      <Card style={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        <Empty description="请选择一段对话查看详情" />
      </Card>
    );
  }

  const renderTurns = () => (
    <div style={{ maxHeight: 'calc(100vh - 480px)', overflow: 'auto' }}>
      {conversation.turns.map((turn) => (
        <div
          key={turn.id}
          style={{
            display: 'flex',
            justifyContent: turn.role === 'agent' ? 'flex-start' : 'flex-end',
            marginBottom: 12,
          }}
        >
          <div
            style={{
              maxWidth: '80%',
              padding: '8px 12px',
              borderRadius: 8,
              background: turn.role === 'agent' ? '#f0f5ff' : '#f6ffed',
              border: `1px solid ${turn.role === 'agent' ? '#adc6ff' : '#b7eb8f'}`,
            }}
          >
            <div style={{ marginBottom: 4 }}>
              <Tag color={turn.role === 'agent' ? 'blue' : 'green'} style={{ fontSize: 11 }}>
                {turn.role === 'agent' ? 'Agent' : '用户'}
              </Tag>
              <Text type="secondary" style={{ fontSize: 11 }}>Turn {turn.turn_number}</Text>
            </div>
            <Text>{turn.content}</Text>
          </div>
        </div>
      ))}
    </div>
  );

  const renderCheckResults = () => (
    <CheckResultPanel checkResults={conversation.check_results} />
  );

  const renderEvidence = () => (
    <EvidenceList evidenceItems={conversation.evidence_items} />
  );

  const renderRawData = () => (
    <pre style={{
      background: '#fafafa',
      padding: 16,
      borderRadius: 8,
      fontSize: 12,
      maxHeight: 'calc(100vh - 480px)',
      overflow: 'auto',
    }}>
      {JSON.stringify(conversation, null, 2)}
    </pre>
  );

  const items = [
    {
      key: 'turns',
      label: `对话轨迹 (${conversation.turn_count}轮)`,
      children: renderTurns(),
    },
    {
      key: 'check',
      label: `评测结果 (${conversation.check_results.length})`,
      children: renderCheckResults(),
    },
    {
      key: 'evidence',
      label: `证据 (${conversation.evidence_items.length})`,
      children: renderEvidence(),
    },
    {
      key: 'raw',
      label: '原始数据',
      children: renderRawData(),
    },
  ];

  return (
    <Card
      size="small"
      title={
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <Text code style={{ fontSize: 12 }}>{conversation.id}</Text>
          <Tag color="blue">{conversation.test_case_name}</Tag>
          <RiskTag level={conversation.risk_level} />
        </div>
      }
    >
      <Descriptions size="small" column={3} style={{ marginBottom: 12 }}>
        <Descriptions.Item label="总分">
          <Text strong style={{ color: conversation.total_score === 0 ? '#f5222d' : '#1677ff' }}>
            {conversation.total_score} / {conversation.max_score}
          </Text>
        </Descriptions.Item>
        <Descriptions.Item label="是否通过">
          {conversation.total_score >= conversation.max_score * 0.6
            ? <Tag color="success">是</Tag>
            : <Tag color="error">否</Tag>
          }
        </Descriptions.Item>
        <Descriptions.Item label="风险等级"><RiskTag level={conversation.risk_level} /></Descriptions.Item>
      </Descriptions>
      <Tabs items={items} size="small" />
    </Card>
  );
};

export default ConversationDetail;
