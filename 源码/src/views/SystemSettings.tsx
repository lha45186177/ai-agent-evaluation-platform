import React from 'react';
import { Card, Form, Select, Slider, Switch, Button, Input, Divider, Typography, Space, message } from 'antd';
import { SaveOutlined } from '@ant-design/icons';
import PageHeader from '../components/common/PageHeader';

const { Text, Title } = Typography;

const SystemSettings: React.FC = () => {
  const [form] = Form.useForm();

  const handleSave = () => {
    form.validateFields().then(() => {
      message.success('设置已保存');
    });
  };

  return (
    <div>
      <PageHeader
        title="系统设置"
        subtitle="配置评测系统的默认参数和策略"
        extra={
          <Button type="primary" icon={<SaveOutlined />} onClick={handleSave}>
            保存设置
          </Button>
        }
      />

      <Form form={form} layout="vertical" style={{ maxWidth: 800 }}>
        <Card title="环境配置" style={{ marginBottom: 16 }}>
          <Form.Item label="默认环境" name="env" initialValue="production">
            <Select>
              <Select.Option value="production">生产环境</Select.Option>
              <Select.Option value="staging">预发布环境</Select.Option>
              <Select.Option value="dev">开发环境</Select.Option>
            </Select>
          </Form.Item>
          <Form.Item label="默认模型" name="default_model" initialValue="model-001">
            <Select>
              <Select.Option value="model-001">默认模型 (GPT-4)</Select.Option>
              <Select.Option value="model-002">备用模型 (GPT-3.5)</Select.Option>
            </Select>
          </Form.Item>
        </Card>

        <Card title="评分权重配置" style={{ marginBottom: 16 }}>
          <Form.Item label="流程完成度权重" name="weight_flow">
            <Slider marks={{ 0: '0', 25: '25', 50: '50', 75: '75', 100: '100' }} defaultValue={40} />
          </Form.Item>
          <Form.Item label="FAQ 准确性权重" name="weight_faq">
            <Slider marks={{ 0: '0', 25: '25', 50: '50', 75: '75', 100: '100' }} defaultValue={20} />
          </Form.Item>
          <Form.Item label="约束遵守权重" name="weight_constraint">
            <Slider marks={{ 0: '0', 25: '25', 50: '50', 75: '75', 100: '100' }} defaultValue={25} />
          </Form.Item>
          <Form.Item label="风险控制权重" name="weight_risk">
            <Slider marks={{ 0: '0', 25: '25', 50: '50', 75: '75', 100: '100' }} defaultValue={15} />
          </Form.Item>
        </Card>

        <Card title="报告模板" style={{ marginBottom: 16 }}>
          <Form.Item label="报告模板" name="report_template" initialValue="standard">
            <Select>
              <Select.Option value="standard">标准模板</Select.Option>
              <Select.Option value="detailed">详细模板</Select.Option>
              <Select.Option value="brief">简要模板</Select.Option>
            </Select>
          </Form.Item>
          <Form.Item label="包含优化建议" name="include_suggestions" valuePropName="checked" initialValue={true}>
            <Switch />
          </Form.Item>
          <Form.Item label="包含用户类型对比" name="include_user_type" valuePropName="checked" initialValue={true}>
            <Switch />
          </Form.Item>
        </Card>

        <Card title="证据抽取策略" style={{ marginBottom: 16 }}>
          <Form.Item label="证据抽取方式" name="evidence_strategy" initialValue="automatic">
            <Select>
              <Select.Option value="automatic">自动抽取</Select.Option>
              <Select.Option value="rule_based">基于规则</Select.Option>
              <Select.Option value="llm_assisted">LLM 辅助</Select.Option>
            </Select>
          </Form.Item>
          <Form.Item label="无证据扣分项处理" name="no_evidence_policy" initialValue="exclude">
            <Select>
              <Select.Option value="exclude">排除出可见评分</Select.Option>
              <Select.Option value="mark">标记为证据缺失</Select.Option>
              <Select.Option value="include">仍然计入评分</Select.Option>
            </Select>
          </Form.Item>
        </Card>

        <Card title="超时策略" style={{ marginBottom: 16 }}>
          <Form.Item label="单次模型调用超时(秒)" name="call_timeout" initialValue={60}>
            <Slider min={10} max={300} marks={{ 10: '10s', 60: '60s', 120: '120s', 300: '300s' }} />
          </Form.Item>
          <Form.Item label="单段对话最大轮次" name="max_turns" initialValue={12}>
            <Slider min={4} max={24} marks={{ 4: '4', 8: '8', 12: '12', 16: '16', 24: '24' }} />
          </Form.Item>
          <Form.Item label="单任务最大并发对话数" name="max_concurrent" initialValue={5}>
            <Slider min={1} max={20} marks={{ 1: '1', 5: '5', 10: '10', 20: '20' }} />
          </Form.Item>
        </Card>

        <Card title="用户权限">
          <Form.Item label="允许创建任务" name="perm_create" valuePropName="checked" initialValue={true}>
            <Switch />
          </Form.Item>
          <Form.Item label="允许查看报告" name="perm_report" valuePropName="checked" initialValue={true}>
            <Switch />
          </Form.Item>
          <Form.Item label="允许修改评测标准" name="perm_criteria" valuePropName="checked" initialValue={false}>
            <Switch />
          </Form.Item>
          <Form.Item label="允许管理系统设置" name="perm_settings" valuePropName="checked" initialValue={false}>
            <Switch />
          </Form.Item>
        </Card>
      </Form>
    </div>
  );
};

export default SystemSettings;
