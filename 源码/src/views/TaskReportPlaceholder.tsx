import React from 'react';
import { Alert } from 'antd';
import { useParams } from 'react-router-dom';
import PageHeader from '../components/common/PageHeader';

const TaskReportPlaceholder: React.FC = () => {
  const { id } = useParams<{ id: string }>();

  return (
    <div>
      <PageHeader title="评测报告" subtitle={`任务 ID：${id || '-'}`} />
      <Alert
        type="info"
        showIcon
        message="Sprint 4 占位页"
        description="Markdown Report 真实生成与展示将在 Sprint 4 实现。当前页面不展示 mock 报告。"
      />
    </div>
  );
};

export default TaskReportPlaceholder;
