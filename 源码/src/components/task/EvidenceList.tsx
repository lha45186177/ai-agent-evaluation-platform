import React from 'react';
import { Card, Typography, Tag, Empty } from 'antd';
import { EvidenceItem } from '../../types/conversation';

const { Text, Paragraph } = Typography;

interface EvidenceListProps {
  evidenceItems: EvidenceItem[];
}

const EvidenceList: React.FC<EvidenceListProps> = ({ evidenceItems }) => {
  if (evidenceItems.length === 0) {
    return <Empty description="暂无证据" image={Empty.PRESENTED_IMAGE_SIMPLE} />;
  }

  return (
    <div>
      {evidenceItems.map((item) => (
        <Card
          key={item.id}
          size="small"
          style={{ marginBottom: 12, borderLeft: '3px solid #f5222d' }}
          title={
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <Tag color="red">{item.criterion_key}</Tag>
              <Text type="secondary" style={{ fontSize: 12 }}>{item.reason}</Text>
            </div>
          }
        >
          {item.turn_details.map((turn, idx) => (
            <div
              key={idx}
              style={{
                padding: '8px 12px',
                marginBottom: 8,
                borderRadius: 6,
                background: turn.role === 'user' ? '#f6ffed' : '#f0f5ff',
                border: `1px solid ${turn.role === 'user' ? '#b7eb8f' : '#adc6ff'}`,
              }}
            >
              <div style={{ marginBottom: 4 }}>
                <Tag color={turn.role === 'user' ? 'green' : 'blue'} style={{ fontSize: 11 }}>
                  Turn {turn.turn_number} - {turn.role === 'user' ? '用户' : 'Agent'}
                </Tag>
              </div>
              <Text>{turn.content}</Text>
            </div>
          ))}
        </Card>
      ))}
    </div>
  );
};

export default EvidenceList;
