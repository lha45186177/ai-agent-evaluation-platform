import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Alert,
  Button,
  Card,
  Collapse,
  Descriptions,
  Empty,
  List,
  Progress,
  Space,
  Spin,
  Tag,
  Typography,
  message,
} from 'antd';
import { DownloadOutlined, FileTextOutlined, LeftOutlined, ReloadOutlined, SyncOutlined } from '@ant-design/icons';
import axios from 'axios';
import { useNavigate, useParams } from 'react-router-dom';
import PageHeader from '../components/common/PageHeader';
import RiskTag from '../components/common/RiskTag';
import { reportApi } from '../api/reportApi';
import { taskApi } from '../api/taskApi';
import { ReportFailedNode, TaskReport as TaskReportType } from '../types/report';
import { EvaluationTask } from '../types/task';
import { formatDateTime } from '../utils/format';
import {
  dimensionLabelMap,
  getFriendlyApiErrorMessage,
  riskExplanationMap,
  stripMockMarkers,
} from '../utils/presentation';

const { Paragraph, Text } = Typography;

const isReportNotFound = (error: unknown) => (
  axios.isAxiosError(error) && error.response?.data?.error?.code === 'REPORT_NOT_FOUND'
);

const scoreColor = (score: number) => {
  if (score >= 80) return '#52c41a';
  if (score >= 60) return '#fa8c16';
  return '#f5222d';
};

const TaskReport: React.FC = () => {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();
  const [task, setTask] = useState<EvaluationTask | null>(null);
  const [report, setReport] = useState<TaskReportType | null>(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const reportJson = report?.report_json || null;
  const cleanMarkdownContent = useMemo(
    () => stripMockMarkers(report?.markdown_content || ''),
    [report?.markdown_content],
  );
  const aggregatedFailedNodes = useMemo(() => {
    const groups = new Map<string, {
      node: ReportFailedNode;
      occurrenceCount: number;
      totalScoreDelta: number;
    }>();
    for (const node of reportJson?.key_failed_nodes || []) {
      const existing = groups.get(node.criterion_name);
      if (existing) {
        existing.occurrenceCount += 1;
        existing.totalScoreDelta += node.score_delta;
      } else {
        groups.set(node.criterion_name, {
          node,
          occurrenceCount: 1,
          totalScoreDelta: node.score_delta,
        });
      }
    }
    return Array.from(groups.values());
  }, [reportJson?.key_failed_nodes]);
  const canGenerate = useMemo(
    () => task?.status === 'evaluation_completed' || (task?.status === 'completed' && Boolean(report)),
    [report, task?.status],
  );

  const loadReport = useCallback(async () => {
    if (!id) return;
    setLoading(true);
    setErrorMessage(null);
    try {
      const currentTask = await taskApi.getTaskById(id);
      setTask(currentTask);
      try {
        setReport(await reportApi.getReportByTaskId(id));
      } catch (error) {
        if (isReportNotFound(error)) setReport(null);
        else throw error;
      }
    } catch (error) {
      setErrorMessage(getFriendlyApiErrorMessage(error, '报告读取失败'));
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    loadReport();
  }, [loadReport]);

  const handleGenerate = async () => {
    if (!id) return;
    setGenerating(true);
    setErrorMessage(null);
    try {
      const generated = await reportApi.generateReport(id);
      setReport(generated);
      setTask(generated.task);
      message.success('评测报告已生成');
    } catch (error) {
      setErrorMessage(getFriendlyApiErrorMessage(error, '评测报告生成失败'));
    } finally {
      setGenerating(false);
    }
  };

  const handleDownload = async () => {
    if (!id || !report) return;
    setDownloading(true);
    try {
      const markdown = await reportApi.getMarkdownByTaskId(id);
      const blob = new Blob([stripMockMarkers(markdown.markdown_content)], { type: 'text/markdown;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `${report.task.name || '评测报告'}.md`.replace(/[\\/:*?"<>|]/g, '_');
      link.click();
      URL.revokeObjectURL(url);
    } catch (error) {
      message.error(getFriendlyApiErrorMessage(error, '报告下载失败'));
    } finally {
      setDownloading(false);
    }
  };

  if (loading) {
    return <div style={{ display: 'flex', justifyContent: 'center', padding: 80 }}><Spin /></div>;
  }

  return (
    <div>
      <PageHeader
        title="评测报告"
        subtitle="查看任务评分、风险证据和优化建议。"
        breadcrumbs={[
          { title: '任务列表', path: '/tasks' },
          { title: '评测执行', path: `/tasks/${id}/run` },
          { title: '评测报告' },
        ]}
        extra={
          <Space>
            <Button icon={<ReloadOutlined />} onClick={loadReport}>刷新</Button>
            {report && (
              <Button icon={<DownloadOutlined />} loading={downloading} onClick={handleDownload}>
                下载报告 Markdown
              </Button>
            )}
          </Space>
        }
      />

      {errorMessage && <Alert type="error" showIcon message={errorMessage} style={{ marginBottom: 16 }} />}

      {!report || !reportJson ? (
        <Card>
          {task?.status === 'evaluation_completed' ? (
            <div style={{ textAlign: 'center', padding: '24px 0' }}>
              <FileTextOutlined style={{ fontSize: 36, color: '#1677ff', marginBottom: 16 }} />
              <Paragraph strong>自动评测已经完成，可以生成评测报告。</Paragraph>
              <Paragraph type="secondary">系统将根据评测结果、规则判断和证据片段生成 Markdown 报告。</Paragraph>
              <Button type="primary" icon={<SyncOutlined />} loading={generating} onClick={handleGenerate}>
                生成评测报告
              </Button>
            </div>
          ) : (
            <Empty
              description="请先完成自动评测，再生成报告。"
            >
              <Button icon={<LeftOutlined />} onClick={() => navigate(`/tasks/${id}/run`)}>
                返回评测执行页
              </Button>
            </Empty>
          )}
        </Card>
      ) : (
        <Space direction="vertical" size={16} style={{ width: '100%' }}>
          <Card title="报告总览" size="small">
            <Descriptions column={4} size="small">
              <Descriptions.Item label="总分">
                <Text strong style={{ fontSize: 24, color: scoreColor(reportJson.overall_score) }}>
                  {reportJson.overall_score}
                </Text>
                <Text type="secondary"> / 100</Text>
              </Descriptions.Item>
              <Descriptions.Item label="风险等级"><RiskTag level={reportJson.risk_level} /></Descriptions.Item>
              <Descriptions.Item label="任务完成情况">{reportJson.task_completion_summary.summary}</Descriptions.Item>
              <Descriptions.Item label="报告状态"><Tag color="success">已生成</Tag></Descriptions.Item>
              <Descriptions.Item label="生成时间" span={4}>
                {report.generated_at ? formatDateTime(report.generated_at) : '-'}
              </Descriptions.Item>
            </Descriptions>
          </Card>

          <Alert
            type={reportJson.risk_level === 'fatal_risk' ? 'error' : reportJson.risk_level === 'major_risk' ? 'warning' : 'info'}
            showIcon
            message="风险等级说明"
            description={riskExplanationMap[reportJson.risk_level]}
          />

          <Card title="维度得分" size="small">
            {Object.entries(reportJson.dimension_scores).map(([dimension, score]) => (
              <div key={dimension} style={{ marginBottom: 12 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                  <Text>{dimensionLabelMap[dimension] || dimension}</Text>
                  <Text>{score} / 100</Text>
                </div>
                <Progress percent={score} showInfo={false} strokeColor={scoreColor(score)} />
              </div>
            ))}
          </Card>

          <Alert
            type={reportJson.risk_level === 'fatal_risk' ? 'error' : 'success'}
            showIcon
            message="严重风险摘要"
            description={reportJson.risk_level === 'fatal_risk' ? reportJson.fatal_summary : '未发现严重风险'}
          />

          <Card title="关键问题" size="small">
            <List
              dataSource={aggregatedFailedNodes}
              locale={{ emptyText: '未发现用户可见问题' }}
              renderItem={({ node, occurrenceCount, totalScoreDelta }) => (
                <List.Item>
                  <div style={{ width: '100%' }}>
                    <Space wrap>
                      <Tag color={node.severity === 'fatal' ? 'red' : 'orange'}>{node.criterion_name}</Tag>
                      <Text type="secondary">出现次数：{occurrenceCount}</Text>
                      <Text type="danger">累计扣分：{totalScoreDelta} 分</Text>
                    </Space>
                    <Paragraph style={{ margin: '8px 0' }}>{node.reason}</Paragraph>
                    <pre style={{ padding: 12, background: '#fafafa', border: '1px solid #f0f0f0', whiteSpace: 'pre-wrap' }}>
                      {stripMockMarkers(node.evidence_quote)}
                    </pre>
                  </div>
                </List.Item>
              )}
            />
          </Card>

          <Card title="证据片段" size="small">
            <List
              dataSource={reportJson.evidence_items}
              locale={{ emptyText: '未发现用户可见扣分证据' }}
              renderItem={(item) => (
                <List.Item>
                  <div style={{ width: '100%' }}>
                    <Text strong>{item.criterion_name}</Text>
                    <pre style={{ marginTop: 8, padding: 12, background: '#fafafa', border: '1px solid #f0f0f0', whiteSpace: 'pre-wrap' }}>
                      {stripMockMarkers(item.quote_text)}
                    </pre>
                    <Paragraph type="secondary" style={{ marginBottom: 4 }}>判断说明：{item.judgement}</Paragraph>
                    <Text type="secondary">扣分原因：{item.deduction_reason}</Text>
                  </div>
                </List.Item>
              )}
            />
          </Card>

          <Card title="优化建议" size="small">
            <List
              dataSource={reportJson.optimization_suggestions}
              locale={{ emptyText: '暂无优化建议' }}
              renderItem={(item) => (
                <List.Item>
                  <Space align="start">
                    <Tag color={item.priority === 1 ? 'red' : item.priority === 2 ? 'orange' : 'blue'}>
                      优先级 {item.priority}
                    </Tag>
                    <Text>{item.suggestion}</Text>
                  </Space>
                </List.Item>
              )}
            />
          </Card>

          <Collapse
            items={[
              {
                key: 'markdown',
                label: 'Markdown 原文',
                children: (
                  <>
                    <Paragraph copyable={{ text: cleanMarkdownContent }}>复制 Markdown 原文</Paragraph>
                    <pre style={{ padding: 16, background: '#fafafa', border: '1px solid #f0f0f0', whiteSpace: 'pre-wrap' }}>
                      {cleanMarkdownContent}
                    </pre>
                  </>
                ),
              },
            ]}
          />

          <Space>
            <Button icon={<LeftOutlined />} onClick={() => navigate(`/tasks/${id}/run`)}>返回评测执行页</Button>
            <Button
              icon={<SyncOutlined />}
              loading={generating}
              disabled={!canGenerate}
              onClick={handleGenerate}
            >
              重新生成评测报告
            </Button>
            <Button type="primary" icon={<DownloadOutlined />} loading={downloading} onClick={handleDownload}>
              下载报告 Markdown
            </Button>
          </Space>
        </Space>
      )}
    </div>
  );
};

export default TaskReport;
