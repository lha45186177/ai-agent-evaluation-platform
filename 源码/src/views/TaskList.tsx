import React, { useEffect, useMemo, useState } from 'react';
import { Alert, Button, Card, Input, Popconfirm, Select, Space, Switch, Table, Tag, Typography, message } from 'antd';
import {
  EyeOutlined,
  FileTextOutlined,
  InboxOutlined,
  PlusOutlined,
  ReloadOutlined,
  SearchOutlined,
  UndoOutlined,
} from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import PageHeader from '../components/common/PageHeader';
import StatusTag from '../components/common/StatusTag';
import { taskApi } from '../api/taskApi';
import { EvaluationTask } from '../types/task';
import { formatDateTime } from '../utils/format';
import { getFriendlyApiErrorMessage, isDemoTestTask } from '../utils/presentation';
import { taskStatusMap } from '../utils/statusMap';

const { Text } = Typography;

const taskSourceLabelMap: Record<string, string> = {
  builtin: '示例任务',
  pasted_text: '自定义指令',
  imported_excel: 'Excel 导入',
};

const TaskList: React.FC = () => {
  const navigate = useNavigate();
  const [tasks, setTasks] = useState<EvaluationTask[]>([]);
  const [loading, setLoading] = useState(false);
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState<string>();
  const [showTestTasks, setShowTestTasks] = useState(false);
  const [showArchivedTasks, setShowArchivedTasks] = useState(false);
  const [loadError, setLoadError] = useState('');

  const loadTasks = async () => {
    setLoading(true);
    setLoadError('');
    try {
      setTasks(await taskApi.getTasks({
        includeArchived: showArchivedTasks,
        includeTestTasks: showTestTasks,
      }));
    } catch (error) {
      const errorMessage = getFriendlyApiErrorMessage(error, '无法加载任务列表，请确认后端已启动');
      setLoadError(errorMessage);
      message.error(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadTasks();
  }, [showArchivedTasks, showTestTasks]);

  const filteredTasks = useMemo(() => tasks.filter((task) => (
    (!search || task.name.toLowerCase().includes(search.toLowerCase()))
    && (!status || task.status === status)
    && (showTestTasks || !isDemoTestTask(task.name))
    && (showArchivedTasks || !task.archived_at)
  )), [tasks, search, showArchivedTasks, showTestTasks, status]);

  const handleArchiveTask = async (task: EvaluationTask) => {
    try {
      await taskApi.archiveTask(task.id);
      message.success('任务已归档');
      await loadTasks();
    } catch (error) {
      message.error(getFriendlyApiErrorMessage(error, '归档任务失败，请稍后重试'));
    }
  };

  const handleUnarchiveTask = async (task: EvaluationTask) => {
    try {
      await taskApi.unarchiveTask(task.id);
      message.success('任务已取消归档');
      await loadTasks();
    } catch (error) {
      message.error(getFriendlyApiErrorMessage(error, '取消归档失败，请稍后重试'));
    }
  };

  const columns = [
    {
      title: '任务名称',
      dataIndex: 'name',
      key: 'name',
      render: (name: string, task: EvaluationTask) => (
        <Space size={6}>
          <Text strong>{name}</Text>
          {task.archived_at && <Tag color="default">已归档</Tag>}
        </Space>
      ),
    },
    {
      title: '来源',
      dataIndex: 'source_type',
      key: 'source_type',
      width: 120,
      render: (sourceType: string) => <Tag>{taskSourceLabelMap[sourceType] || sourceType}</Tag>,
    },
    {
      title: '当前状态',
      dataIndex: 'status',
      key: 'status',
      width: 140,
      render: (taskStatus: EvaluationTask['status']) => <StatusTag status={taskStatus} />,
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 180,
      render: (createdAt: string) => formatDateTime(createdAt),
    },
    {
      title: '操作',
      key: 'action',
      width: 220,
      render: (_: unknown, task: EvaluationTask) => (
        <Space size={4}>
          <Button
            type="primary"
            size="small"
            icon={task.status === 'completed' ? <FileTextOutlined /> : <EyeOutlined />}
            onClick={() => navigate(task.status === 'completed' ? `/tasks/${task.id}/report` : `/tasks/${task.id}/run`)}
          >
            {task.status === 'completed' ? '查看报告' : '继续评测'}
          </Button>
          <Button size="small" onClick={() => navigate(`/tasks/${task.id}/run`)}>
            运行详情
          </Button>
          {task.archived_at ? (
            <Button
              size="small"
              icon={<UndoOutlined />}
              onClick={() => handleUnarchiveTask(task)}
            >
              取消归档
            </Button>
          ) : (
            <Popconfirm
              title="归档任务"
              description="归档后任务将从默认列表隐藏，但不会删除历史报告和评测数据。"
              okText="归档"
              cancelText="取消"
              onConfirm={() => handleArchiveTask(task)}
            >
              <Button size="small" icon={<InboxOutlined />}>归档任务</Button>
            </Popconfirm>
          )}
        </Space>
      ),
    },
  ];

  return (
    <div>
      <PageHeader
        title="评测任务"
        subtitle="创建任务、运行评测并查看可解释报告"
        extra={
          <Space>
            <Button icon={<ReloadOutlined />} onClick={loadTasks}>刷新</Button>
            <Button type="primary" icon={<PlusOutlined />} onClick={() => navigate('/tasks/new')}>
              新建评测任务
            </Button>
          </Space>
        }
      />

      {loadError && <Alert type="error" showIcon message={loadError} style={{ marginBottom: 16 }} />}

      <Card size="small" style={{ marginBottom: 16 }} styles={{ body: { padding: '12px 16px' } }}>
        <Space>
          <Input
            placeholder="搜索任务名称"
            prefix={<SearchOutlined />}
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            style={{ width: 240 }}
            allowClear
          />
          <Select placeholder="状态筛选" value={status} onChange={setStatus} style={{ width: 180 }} allowClear>
            {Object.entries(taskStatusMap).map(([value, config]) => (
              <Select.Option key={value} value={value}>{config.label}</Select.Option>
            ))}
          </Select>
          <Space size={6}>
            <Switch size="small" checked={showTestTasks} onChange={setShowTestTasks} />
            <Text>显示测试任务</Text>
          </Space>
          <Space size={6}>
            <Switch size="small" checked={showArchivedTasks} onChange={setShowArchivedTasks} />
            <Text>显示归档任务</Text>
          </Space>
        </Space>
      </Card>

      <Card>
        <Table
          columns={columns}
          dataSource={filteredTasks}
          loading={loading}
          rowKey="id"
          size="small"
          pagination={{ pageSize: 10 }}
        />
      </Card>
    </div>
  );
};

export default TaskList;
