import React, { useState } from 'react';
import { Card, List, Typography, Tag, Button, Space, Empty } from 'antd';
import { DownloadOutlined, FileTextOutlined } from '@ant-design/icons';
import PageHeader from '../components/common/PageHeader';
import RiskTag from '../components/common/RiskTag';
import ReportPreview from '../components/report/ReportPreview';
import MarkdownReport from '../components/report/MarkdownReport';
import { mockReports } from '../mock/reports';
import { formatDateTime } from '../utils/format';

const { Text } = Typography;

const ReportCenter: React.FC = () => {
  const [selectedReportId, setSelectedReportId] = useState<string>(mockReports[0]?.id || '');
  const [viewMode, setViewMode] = useState<'preview' | 'markdown'>('preview');
  const selectedReport = mockReports.find((r) => r.id === selectedReportId) || null;

  const handleExport = () => {
    if (!selectedReport) return;
    const blob = new Blob([selectedReport.markdown_content], { type: 'text/markdown' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${selectedReport.task_name}_报告.md`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div style={{ height: 'calc(100vh - 120px)', display: 'flex', flexDirection: 'column' }}>
      <PageHeader
        title="报告中心"
        subtitle="查看所有评测报告"
        extra={
          <Space>
            <Button
              type={viewMode === 'preview' ? 'primary' : 'default'}
              onClick={() => setViewMode('preview')}
            >
              结构化预览
            </Button>
            <Button
              type={viewMode === 'markdown' ? 'primary' : 'default'}
              onClick={() => setViewMode('markdown')}
            >
              Markdown
            </Button>
            {selectedReport && (
              <Button icon={<DownloadOutlined />} onClick={handleExport}>
                导出 Markdown
              </Button>
            )}
          </Space>
        }
      />

      <div style={{ display: 'flex', gap: 16, flex: 1, minHeight: 0 }}>
        {/* Left: Report List */}
        <Card
          size="small"
          title="报告列表"
          style={{ width: 320, flexShrink: 0, overflow: 'auto' }}
          styles={{ body: { padding: 0 } }}
        >
          <List
            dataSource={mockReports}
            renderItem={(report) => (
              <div
                key={report.id}
                onClick={() => setSelectedReportId(report.id)}
                style={{
                  padding: '12px 16px',
                  cursor: 'pointer',
                  background: report.id === selectedReportId ? '#e6f4ff' : undefined,
                  borderBottom: '1px solid #f0f0f0',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 4 }}>
                  <Text strong style={{ fontSize: 13 }}>{report.task_name}</Text>
                  <RiskTag level={report.risk_level} />
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <Text style={{ fontSize: 20, fontWeight: 700, color: report.total_score >= 80 ? '#52c41a' : report.total_score >= 60 ? '#fa8c16' : '#f5222d' }}>
                    {report.total_score}
                  </Text>
                  <Text type="secondary" style={{ fontSize: 12 }}>{formatDateTime(report.created_at)}</Text>
                </div>
              </div>
            )}
          />
        </Card>

        {/* Right: Report Detail */}
        <div style={{ flex: 1, overflow: 'auto' }}>
          {selectedReport ? (
            viewMode === 'preview' ? (
              <ReportPreview report={selectedReport} />
            ) : (
              <MarkdownReport content={selectedReport.markdown_content} />
            )
          ) : (
            <Card style={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <Empty description="请选择一份报告" />
            </Card>
          )}
        </div>
      </div>
    </div>
  );
};

export default ReportCenter;
