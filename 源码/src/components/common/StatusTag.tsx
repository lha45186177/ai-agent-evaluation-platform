import React from 'react';
import { Tag } from 'antd';
import { taskStatusMap } from '../../utils/statusMap';
import { TaskStatus } from '../../types/task';

interface StatusTagProps {
  status: TaskStatus;
}

const StatusTag: React.FC<StatusTagProps> = ({ status }) => {
  const config = taskStatusMap[status] || { label: status, color: 'default' };
  return <Tag color={config.color}>{config.label}</Tag>;
};

export default StatusTag;
