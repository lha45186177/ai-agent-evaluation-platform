import React from 'react';
import { Card, Statistic } from 'antd';

interface StatCardProps {
  title: string;
  value: number | string;
  prefix?: React.ReactNode;
  suffix?: string;
  valueStyle?: React.CSSProperties;
  color?: string;
}

const StatCard: React.FC<StatCardProps> = ({ title, value, prefix, suffix, valueStyle, color }) => {
  return (
    <Card
      size="small"
      style={{ borderRadius: 8 }}
      styles={{ body: { padding: '16px 20px' } }}
    >
      <Statistic
        title={<span style={{ fontSize: 13, color: '#8c8c8c' }}>{title}</span>}
        value={value}
        prefix={prefix}
        suffix={suffix}
        styles={{ content: { fontSize: 28, fontWeight: 600, color: color, ...valueStyle } }}
      />
    </Card>
  );
};

export default StatCard;
