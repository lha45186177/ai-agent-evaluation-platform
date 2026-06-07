import React from 'react';
import { Card, Descriptions, Typography, Progress, Space, Divider, List, Tag } from 'antd';
import { EvaluationReport } from '../../types/report';
import RiskTag from '../common/RiskTag';

const { Text, Title } = Typography;

interface ReportPreviewProps {
  report: EvaluationReport;
}

const ReportPreview: React.FC<ReportPreviewProps> = ({ report }) => {
  const scoreColor = report.total_score >= 80 ? '#52c41a' : report.total_score >= 60 ? '#fa8c16' : '#f5222d';

  return (
    <div>
      <Card size="small" style={{ marginBottom: 16 }}>
        <Descriptions column={2} size="small">
          <Descriptions.Item label="总体评分">
            <Text strong style={{ fontSize: 24, color: scoreColor }}>
              {report.total_score}
            </Text>
            <Text type="secondary"> / {report.max_score}</Text>
          </Descriptions.Item>
          <Descriptions.Item label="风险等级">
            <RiskTag level={report.risk_level} />
          </Descriptions.Item>
          <Descriptions.Item label="任务完成度">
            {report.completed_flow_nodes}/{report.total_flow_nodes} 流程节点
          </Descriptions.Item>
          <Descriptions.Item label="任务完成">
            {report.task_completed ? <Tag color="success">是</Tag> : <Tag color="error">否</Tag>}
          </Descriptions.Item>
        </Descriptions>
      </Card>

      {report.fatal_risk_summary && (
        <Card size="small" style={{ marginBottom: 16, borderLeft: '3px solid #f5222d' }}>
          <Text type="danger" strong>⚠️ 致命风险</Text>
          <div style={{ marginTop: 4 }}>
            <Text>{report.fatal_risk_summary}</Text>
          </div>
        </Card>
      )}

      <Card title="各维度得分" size="small" style={{ marginBottom: 16 }}>
        {report.dimension_scores.map((dim) => (
          <div key={dim.dimension} style={{ marginBottom: 12 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
              <Text>{dim.label}</Text>
              <Text>{dim.score} / {dim.max_score} ({dim.percentage}%)</Text>
            </div>
            <Progress
              percent={dim.percentage}
              showInfo={false}
              strokeColor={dim.percentage >= 80 ? '#52c41a' : dim.percentage >= 60 ? '#fa8c16' : '#f5222d'}
            />
          </div>
        ))}
      </Card>

      {report.failed_nodes.length > 0 && (
        <Card title="关键失败节点" size="small" style={{ marginBottom: 16 }}>
          <List
            dataSource={report.failed_nodes}
            renderItem={(node) => (
              <List.Item>
                <div style={{ width: '100%' }}>
                  <Space>
                    <Tag color="red">{node.criterion_key}</Tag>
                    <Text strong>{node.name}</Text>
                    <Text type="danger">-{Math.abs(node.score_delta)}分</Text>
                  </Space>
                  <div style={{ marginTop: 4 }}>
                    <Text type="secondary">{node.reason}</Text>
                  </div>
                </div>
              </List.Item>
            )}
          />
        </Card>
      )}

      {report.optimization_suggestions.length > 0 && (
        <Card title="优化建议" size="small" style={{ marginBottom: 16 }}>
          <List
            dataSource={report.optimization_suggestions}
            renderItem={(item) => (
              <List.Item>
                <div>
                  <Tag color={item.priority === 1 ? 'red' : item.priority === 2 ? 'orange' : 'blue'}>
                    优先级 {item.priority}
                  </Tag>
                  <Text>{item.suggestion}</Text>
                </div>
              </List.Item>
            )}
          />
        </Card>
      )}

      {report.user_type_performance.length > 0 && (
        <Card title="不同用户类型表现" size="small">
          <List
            dataSource={report.user_type_performance}
            renderItem={(item) => (
              <List.Item>
                <div style={{ width: '100%', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <div>
                    <Text strong>{item.user_type}</Text>
                    <Text type="secondary" style={{ marginLeft: 8 }}>({item.conversation_count}段对话)</Text>
                  </div>
                  <Space>
                    <Text strong style={{ color: item.avg_score >= 80 ? '#52c41a' : item.avg_score >= 60 ? '#fa8c16' : '#f5222d' }}>
                      {item.avg_score}分
                    </Text>
                    {item.main_issues.map((issue, idx) => (
                      <Tag key={idx} color="orange">{issue}</Tag>
                    ))}
                  </Space>
                </div>
              </List.Item>
            )}
          />
        </Card>
      )}
    </div>
  );
};

export default ReportPreview;
