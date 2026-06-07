import React from 'react';
import { Tag } from 'antd';
import { riskLevelTagColor, riskLevelMap } from '../../utils/statusMap';
import { RiskLevel } from '../../types/task';

interface RiskTagProps {
  level: RiskLevel | undefined;
}

const RiskTag: React.FC<RiskTagProps> = ({ level }) => {
  if (!level) return <Tag>-</Tag>;
  const config = riskLevelMap[level];
  const color = riskLevelTagColor[level];
  return <Tag color={color}>{config.label}</Tag>;
};

export default RiskTag;
