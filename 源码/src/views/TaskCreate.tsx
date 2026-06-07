import React, { useEffect, useMemo, useState } from 'react';
import { Alert, Button, Card, Divider, Form, Input, Radio, Space, Steps, Table, Tag, Typography, Upload, message } from 'antd';
import { CheckOutlined, PlayCircleOutlined, PlusOutlined, ThunderboltOutlined, UploadOutlined } from '@ant-design/icons';
import { useNavigate, useSearchParams } from 'react-router-dom';
import PageHeader from '../components/common/PageHeader';
import TaskSpecPanel from '../components/task/TaskSpecPanel';
import { getApiErrorMessage } from '../api/request';
import { BuiltinTaskSummary, taskApi } from '../api/taskApi';
import { EvaluationTask, ExcelImportResult, ExcelImportTask, TaskSourceType } from '../types/task';
import { EvaluationCriterion, TaskSpec } from '../types/taskSpec';
import { criterionCategoryMap, judgeMethodMap, severityMap } from '../utils/statusMap';
import { dimensionLabelMap, getFriendlyApiErrorMessage } from '../utils/presentation';

const { TextArea } = Input;
const { Paragraph, Text } = Typography;

type CreationSourceType = Extract<TaskSourceType, 'builtin' | 'pasted_text' | 'imported_excel'>;

const testFocusMap: Record<string, string> = {
  delivery_contract_notice: '测试 Agent 是否能完成通知、解释规则、处理拒绝和避免越权承诺。',
  course_live_upgrade: '测试 Agent 是否能解释直播升级、区分适用场景、处理忙碌情况并及时结束高风险通话。',
};

const TaskCreate: React.FC = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [form] = Form.useForm();
  const [sourceType, setSourceType] = useState<CreationSourceType>('builtin');
  const [builtinTasks, setBuiltinTasks] = useState<BuiltinTaskSummary[]>([]);
  const [task, setTask] = useState<EvaluationTask>();
  const [taskSpec, setTaskSpec] = useState<TaskSpec>();
  const [criteria, setCriteria] = useState<EvaluationCriterion[]>([]);
  const [excelFile, setExcelFile] = useState<File>();
  const [excelImportResult, setExcelImportResult] = useState<ExcelImportResult>();
  const [currentStep, setCurrentStep] = useState(0);
  const [submitting, setSubmitting] = useState(false);
  const [importingExcel, setImportingExcel] = useState(false);
  const [notice, setNotice] = useState('');
  const [generatingTaskSpec, setGeneratingTaskSpec] = useState(false);
  const selectedBuiltinKey = Form.useWatch('builtin_key', form);
  const existingTaskId = searchParams.get('task_id');

  useEffect(() => {
    taskApi.getBuiltinTasks()
      .then(setBuiltinTasks)
      .catch((error) => message.error(getApiErrorMessage(error, '无法加载示例任务，请确认服务已启动')));
  }, []);

  useEffect(() => {
    if (!existingTaskId) return;
    taskApi.getTaskById(existingTaskId)
      .then((loadedTask) => {
        setTask(loadedTask);
        setSourceType(loadedTask.source_type as CreationSourceType);
        form.setFieldsValue({
          name: loadedTask.name,
          source_type: loadedTask.source_type,
          raw_instruction: loadedTask.raw_instruction,
        });
        setCurrentStep(1);
      })
      .catch((error) => message.error(getFriendlyApiErrorMessage(error, '无法加载已导入任务')));
  }, [existingTaskId, form]);

  const selectedBuiltin = useMemo(
    () => builtinTasks.find((builtin) => builtin.key === selectedBuiltinKey),
    [builtinTasks, selectedBuiltinKey],
  );
  const goToPreviousStep = () => setCurrentStep((step) => Math.max(0, step - 1));

  const handleCreate = async () => {
    setSubmitting(true);
    setNotice('');
    try {
      const values = await form.validateFields();
      const createdTask = await taskApi.createTask({
        name: values.name,
        source_type: sourceType === 'builtin' ? 'builtin' : 'pasted_text',
        builtin_key: sourceType === 'builtin' ? values.builtin_key : undefined,
        raw_instruction: sourceType === 'pasted_text' ? values.raw_instruction : undefined,
      });
      setTask(createdTask);
      setCurrentStep(1);
      message.success('评测任务已创建');
    } catch (error) {
      if (error && typeof error === 'object' && 'errorFields' in error) return;
      message.error(getFriendlyApiErrorMessage(error));
    } finally {
      setSubmitting(false);
    }
  };

  const handleExcelImport = async () => {
    if (!excelFile) {
      message.warning('请先选择 Excel 文件');
      return;
    }
    setImportingExcel(true);
    setExcelImportResult(undefined);
    try {
      const result = await taskApi.importExcelTasks(excelFile);
      setExcelImportResult(result);
      if (result.skipped_count > 0) {
        message.warning(`已导入 ${result.imported_count} 条任务，跳过 ${result.skipped_count} 行。`);
        return;
      }
      message.success(`已导入 ${result.imported_count} 条任务`);
    } catch (error) {
      message.error(getFriendlyApiErrorMessage(error, 'Excel 上传失败，请检查文件内容'));
    } finally {
      setImportingExcel(false);
    }
  };

  const handleGenerate = async () => {
    if (!task) return;
    setSubmitting(true);
    setGeneratingTaskSpec(true);
    setNotice('');
    try {
      const generated = await taskApi.generateTaskSpec(task.id);
      setTask(generated.task);
      setTaskSpec(generated.task_spec);
      setCriteria(generated.criteria);
      setCurrentStep(2);
      message.success('评测标准已生成');
    } catch (error) {
      const errorMessage = getFriendlyApiErrorMessage(error, '评测标准生成失败，请稍后重试');
      setNotice(errorMessage);
      message.warning(errorMessage);
    } finally {
      setSubmitting(false);
      setGeneratingTaskSpec(false);
    }
  };

  const handleConfirm = async () => {
    if (!task) return;
    setSubmitting(true);
    try {
      setTaskSpec(await taskApi.confirmTaskSpec(task.id));
      setCurrentStep(3);
      message.success('评测标准已确认');
    } catch (error) {
      message.error(getFriendlyApiErrorMessage(error));
    } finally {
      setSubmitting(false);
    }
  };

  const openImportedTask = (importedTask: ExcelImportTask) => {
    navigate(`/tasks/new?task_id=${importedTask.task_id}`);
  };

  const criterionColumns = [
    { title: '规则名称', dataIndex: 'name', key: 'name', width: 180 },
    {
      title: '类型',
      dataIndex: 'category',
      key: 'category',
      width: 90,
      render: (category: string) => criterionCategoryMap[category] || category,
    },
    {
      title: '评分维度',
      dataIndex: 'score_dimension',
      key: 'score_dimension',
      width: 140,
      render: (dimension: string) => dimensionLabelMap[dimension] || dimension,
    },
    {
      title: '判断方式',
      dataIndex: 'judge_method',
      key: 'judge_method',
      width: 100,
      render: (method: string) => judgeMethodMap[method] || method,
    },
    { title: '通过条件', dataIndex: 'pass_condition', key: 'pass_condition' },
    {
      title: '风险级别',
      dataIndex: 'severity',
      key: 'severity',
      width: 100,
      render: (severity: string) => {
        const config = severityMap[severity];
        return <Tag color={config?.color || 'default'}>{config?.label || severity}</Tag>;
      },
    },
    { title: '权重', dataIndex: 'weight', key: 'weight', width: 70 },
  ];

  const importResultColumns = [
    { title: '任务名称', dataIndex: 'name', key: 'name', width: 220 },
    { title: '指令预览', dataIndex: 'raw_instruction_preview', key: 'raw_instruction_preview' },
    {
      title: '操作',
      key: 'action',
      width: 160,
      render: (_: unknown, importedTask: ExcelImportTask) => (
        <Button type="link" onClick={() => openImportedTask(importedTask)}>
          去生成评测标准
        </Button>
      ),
    },
  ];

  return (
    <div>
      <PageHeader
        title="新建评测任务"
        subtitle="选择内置任务或粘贴任务指令，生成可执行评测标准。"
      />

      <Steps
        current={currentStep}
        items={[
          { title: '选择任务来源' },
          { title: '生成评测标准' },
          { title: '确认评测标准' },
          { title: '进入评测执行' },
        ]}
        style={{ marginBottom: 24 }}
      />

      {currentStep === 0 && (
        <Card>
          <Form form={form} layout="vertical" style={{ maxWidth: 920 }} initialValues={{ source_type: 'builtin' }}>
            {sourceType !== 'imported_excel' && (
              <Form.Item
                label="任务名称"
                name="name"
                rules={[{ required: true, message: '请输入任务名称' }]}
                extra="建议使用能说明业务场景的名称，方便后续查找和展示。"
              >
                <Input placeholder="例如：飞毛腿骑手合同生效通知评测" />
              </Form.Item>
            )}

            <Form.Item label="任务来源" name="source_type">
              <Radio.Group
                onChange={(event) => {
                  setSourceType(event.target.value);
                  setExcelImportResult(undefined);
                  setNotice('');
                }}
              >
                <Space direction="vertical" size={12}>
                  <Radio value="builtin">
                    <Text strong>使用示例任务</Text>
                    <Text type="secondary"> 系统已内置外呼任务样例，可直接生成评测标准并体验完整评测流程。</Text>
                  </Radio>
                  <Radio value="pasted_text">
                    <Text strong>粘贴自定义任务指令</Text>
                    <Text type="secondary"> 粘贴完整外呼任务指令，用于后续生成评测标准。</Text>
                  </Radio>
                  <Radio value="imported_excel">
                    <Text strong>上传 Excel 批量导入</Text>
                    <Text type="secondary"> 批量创建评测任务池，导入后逐个生成评测标准。</Text>
                  </Radio>
                </Space>
              </Radio.Group>
            </Form.Item>

            {sourceType === 'builtin' ? (
              <Form.Item label="选择示例任务" name="builtin_key" rules={[{ required: true, message: '请选择示例任务' }]}>
                <Radio.Group style={{ width: '100%' }}>
                  <Space direction="vertical" size={12} style={{ width: '100%' }}>
                    {builtinTasks.map((builtin) => (
                      <Card
                        key={builtin.key}
                        size="small"
                        hoverable
                        onClick={() => form.setFieldValue('builtin_key', builtin.key)}
                        style={{ borderColor: selectedBuiltinKey === builtin.key ? '#1677ff' : undefined }}
                      >
                        <Radio value={builtin.key}><Text strong>{builtin.name}</Text></Radio>
                        <Paragraph type="secondary" style={{ margin: '8px 0 4px 24px' }}>
                          <Text strong>适用场景：</Text>{builtin.description}
                        </Paragraph>
                        <Paragraph type="secondary" style={{ margin: '4px 0 4px 24px' }}>
                          <Text strong>任务目标：</Text>{builtin.goal}
                        </Paragraph>
                        <Paragraph type="secondary" style={{ margin: '4px 0 0 24px' }}>
                          <Text strong>主要测试内容：</Text>{testFocusMap[builtin.key]}
                        </Paragraph>
                      </Card>
                    ))}
                  </Space>
                </Radio.Group>
              </Form.Item>
            ) : (
              sourceType === 'pasted_text' ? (
              <Form.Item label="任务指令" name="raw_instruction" rules={[{ required: true, message: '请输入任务指令' }]}>
                <TextArea rows={8} placeholder="请粘贴完整外呼任务指令，包括目标、流程、FAQ、约束和高风险情况。" />
              </Form.Item>
              ) : (
                <Card size="small" title="上传 Excel 批量导入" style={{ marginBottom: 16 }}>
                  <Space direction="vertical" size={12} style={{ width: '100%' }}>
                    <Alert
                      type="info"
                      showIcon
                      message="Excel 导入只创建任务，不会自动调用模型生成评测标准。"
                      description="Excel 需要包含“任务指令示例”列；可选包含 id 列。导入后任务会进入任务列表，仍需逐个打开并生成评测标准。"
                    />
                    <Upload
                      accept=".xlsx"
                      maxCount={1}
                      beforeUpload={(file) => {
                        setExcelFile(file as File);
                        return false;
                      }}
                      onRemove={() => {
                        setExcelFile(undefined);
                        return true;
                      }}
                    >
                      <Button icon={<UploadOutlined />}>选择 Excel 文件</Button>
                    </Upload>
                    <Space>
                      <Button
                        type="primary"
                        icon={<UploadOutlined />}
                        loading={importingExcel}
                        onClick={handleExcelImport}
                      >
                        上传并导入任务
                      </Button>
                      <Button onClick={() => navigate('/tasks')}>跳转到任务列表</Button>
                    </Space>
                    {excelImportResult && (
                      <Card size="small" title="上传结果">
                        <Alert
                          type={excelImportResult.skipped_count > 0 ? 'warning' : 'success'}
                          showIcon
                          message={
                            excelImportResult.skipped_count > 0
                              ? `已导入 ${excelImportResult.imported_count} 条任务，跳过 ${excelImportResult.skipped_count} 行。`
                              : `已导入 ${excelImportResult.imported_count} 条任务。`
                          }
                          description={excelImportResult.errors.length > 0 ? '部分行未导入，请查看原因。' : undefined}
                          style={{ marginBottom: 12 }}
                        />
                        {excelImportResult.errors.length > 0 && (
                          <Table
                            rowKey="row_index"
                            size="small"
                            pagination={false}
                            dataSource={excelImportResult.errors}
                            columns={[
                              { title: '行号', dataIndex: 'row_index', width: 100 },
                              { title: '原因', dataIndex: 'reason' },
                            ]}
                            style={{ marginBottom: 12 }}
                          />
                        )}
                        <Table
                          rowKey="task_id"
                          size="small"
                          pagination={{ pageSize: 6 }}
                          dataSource={excelImportResult.tasks}
                          columns={importResultColumns}
                        />
                      </Card>
                    )}
                  </Space>
                </Card>
              )
            )}

            {sourceType === 'builtin' && selectedBuiltin && (
              <Alert
                type="info"
                showIcon
                message={`已选择：${selectedBuiltin.name}`}
                description="创建后，系统会根据任务指令生成可执行评测标准。"
                style={{ marginBottom: 16 }}
              />
            )}

            {sourceType !== 'imported_excel' && (
              <Space>
                <Button onClick={() => navigate('/tasks')}>返回任务列表</Button>
                <Button type="primary" icon={<PlusOutlined />} loading={submitting} onClick={handleCreate}>
                  创建评测任务
                </Button>
              </Space>
            )}
          </Form>
        </Card>
      )}

      {currentStep === 1 && task && (
        <Card>
          <Text strong style={{ fontSize: 16, display: 'block', marginBottom: 8 }}>{task.name}</Text>
          <Paragraph type="secondary">
            任务已创建。系统将把任务指令拆解为流程、知识点、约束和风险规则，形成后续评测依据。
          </Paragraph>
          {generatingTaskSpec && (
            <Alert
              type="info"
              showIcon
              message="正在解析任务指令并生成评测标准..."
              style={{ marginBottom: 16 }}
            />
          )}
          {notice && <Alert type="warning" showIcon message={notice} style={{ marginBottom: 16 }} />}
          <Space>
            <Button onClick={goToPreviousStep}>返回上一步</Button>
            <Button type="primary" icon={<ThunderboltOutlined />} loading={submitting} onClick={handleGenerate}>
              生成评测标准
            </Button>
          </Space>
        </Card>
      )}

      {currentStep === 2 && taskSpec && (
        <>
          <TaskSpecPanel taskSpec={taskSpec} />
          <Card
            title={`评测规则（${criteria.length}）`}
            size="small"
          >
            <Paragraph type="secondary">
              每条评测规则都会在后续模拟对话中被检查，并用于生成评分、证据和报告。
            </Paragraph>
            <Table columns={criterionColumns} dataSource={criteria} rowKey="id" size="small" pagination={{ pageSize: 8 }} />
          </Card>
          <Divider />
          <Space>
            <Button onClick={goToPreviousStep}>返回上一步</Button>
            <Button type="primary" icon={<CheckOutlined />} loading={submitting} onClick={handleConfirm}>
              确认评测标准
            </Button>
          </Space>
        </>
      )}

      {currentStep === 3 && taskSpec && task && (
        <Card>
          <Text strong style={{ fontSize: 16, display: 'block', marginBottom: 8 }}>评测标准已确认</Text>
          <Text type="secondary">下一步将生成测试用例，并运行多轮模拟对话测试。</Text>
          <Divider />
          <Space>
            <Button onClick={goToPreviousStep}>返回上一步</Button>
            <Button type="primary" icon={<PlayCircleOutlined />} onClick={() => navigate(`/tasks/${task.id}/run`)}>
              进入评测执行
            </Button>
          </Space>
        </Card>
      )}
    </div>
  );
};

export default TaskCreate;
