import { EvaluationTask, ExcelImportResult } from '../types/task';
import { EvaluationCriterion, TaskSpec } from '../types/taskSpec';
import { AgentConfig, AgentConfigPayload, AgentConfigTestResult } from '../types/agent';
import { ModelConfigStatus, ModelConfigTestResult } from '../types/model';
import {
  ConversationRunPayload,
  ConversationRunResult,
  GenerateTestCasesPayload,
  GeneratedTestCases,
  Sprint2Conversation,
  Sprint2TestCase,
} from '../types/sprint2';
import {
  CheckResult,
  EvaluationResult,
  EvaluationRunResult,
  EvidenceItem,
} from '../types/sprint3';
import request from './request';

export interface BuiltinTaskSummary {
  key: string;
  name: string;
  description: string;
  goal: string;
}

export interface CreateEvaluationTaskPayload {
  name: string;
  source_type: 'builtin' | 'pasted_text';
  builtin_key?: string;
  raw_instruction?: string;
}

export interface TaskListOptions {
  includeArchived?: boolean;
  includeTestTasks?: boolean;
}

export interface GeneratedTaskSpec {
  task: EvaluationTask;
  task_spec: TaskSpec;
  criteria: EvaluationCriterion[];
}

export const taskApi = {
  async getBuiltinTasks(): Promise<BuiltinTaskSummary[]> {
    return request.get<never, BuiltinTaskSummary[]>('/builtin-tasks');
  },
  async createTask(payload: CreateEvaluationTaskPayload): Promise<EvaluationTask> {
    return request.post<never, EvaluationTask>('/evaluation-tasks', payload);
  },
  async importExcelTasks(file: File): Promise<ExcelImportResult> {
    const formData = new FormData();
    formData.append('file', file);
    return request.post<never, ExcelImportResult>('/evaluation-tasks/import-excel', formData, {
      timeout: 10 * 60 * 1000,
    });
  },
  async getTasks(options: TaskListOptions = {}): Promise<EvaluationTask[]> {
    const { includeArchived = false, includeTestTasks = false } = options;
    return request.get<never, EvaluationTask[]>('/evaluation-tasks', {
      params: {
        include_archived: includeArchived,
        include_test_tasks: includeTestTasks,
      },
    });
  },
  async getTaskById(id: string): Promise<EvaluationTask> {
    return request.get<never, EvaluationTask>(`/evaluation-tasks/${id}`);
  },
  async archiveTask(taskId: string): Promise<EvaluationTask> {
    return request.patch<never, EvaluationTask>(`/evaluation-tasks/${taskId}/archive`);
  },
  async unarchiveTask(taskId: string): Promise<EvaluationTask> {
    return request.patch<never, EvaluationTask>(`/evaluation-tasks/${taskId}/unarchive`);
  },
  async generateTaskSpec(taskId: string): Promise<GeneratedTaskSpec> {
    return request.post<never, GeneratedTaskSpec>(`/evaluation-tasks/${taskId}/task-spec`, undefined, {
      timeout: 10 * 60 * 1000,
    });
  },
  async getTaskSpec(taskId: string): Promise<TaskSpec> {
    return request.get<never, TaskSpec>(`/evaluation-tasks/${taskId}/task-spec`);
  },
  async confirmTaskSpec(taskId: string): Promise<TaskSpec> {
    return request.post<never, TaskSpec>(`/evaluation-tasks/${taskId}/task-spec/confirm`);
  },
  async getCriteria(taskId: string): Promise<EvaluationCriterion[]> {
    return request.get<never, EvaluationCriterion[]>(`/evaluation-tasks/${taskId}/criteria`);
  },
  async getModelConfigStatus(): Promise<ModelConfigStatus> {
    return request.get<never, ModelConfigStatus>('/model-config/status');
  },
  async testModelConfig(): Promise<ModelConfigTestResult> {
    return request.post<never, ModelConfigTestResult>('/model-config/test', {});
  },
  async getAgentConfigs(options: { includeArchived?: boolean } = {}): Promise<AgentConfig[]> {
    return request.get<never, AgentConfig[]>('/agent-configs', {
      params: { include_archived: options.includeArchived ?? false },
    });
  },
  async createAgentConfig(payload: AgentConfigPayload): Promise<AgentConfig> {
    return request.post<never, AgentConfig>('/agent-configs', payload);
  },
  async updateAgentConfig(agentId: string, payload: Partial<AgentConfigPayload>): Promise<AgentConfig> {
    return request.patch<never, AgentConfig>(`/agent-configs/${agentId}`, payload);
  },
  async archiveAgentConfig(agentId: string): Promise<AgentConfig> {
    return request.patch<never, AgentConfig>(`/agent-configs/${agentId}/archive`);
  },
  async unarchiveAgentConfig(agentId: string): Promise<AgentConfig> {
    return request.patch<never, AgentConfig>(`/agent-configs/${agentId}/unarchive`);
  },
  async deleteAgentConfig(agentId: string): Promise<void> {
    return request.delete<never, void>(`/agent-configs/${agentId}`);
  },
  async testAgentConfig(agentId: string): Promise<AgentConfigTestResult> {
    return request.post<never, AgentConfigTestResult>(`/agent-configs/${agentId}/test`, {});
  },
  async generateTestCases(taskId: string, payload: GenerateTestCasesPayload): Promise<GeneratedTestCases> {
    return request.post<never, GeneratedTestCases>(`/evaluation-tasks/${taskId}/test-cases:generate`, payload, {
      timeout: 10 * 60 * 1000,
    });
  },
  async getTestCases(taskId: string): Promise<Sprint2TestCase[]> {
    return request.get<never, Sprint2TestCase[]>(`/evaluation-tasks/${taskId}/test-cases`);
  },
  async runConversations(taskId: string, payload: ConversationRunPayload = {}): Promise<ConversationRunResult> {
    return request.post<never, ConversationRunResult>(`/evaluation-tasks/${taskId}/conversations:run`, payload, {
      timeout: 10 * 60 * 1000,
    });
  },
  async getConversations(taskId: string): Promise<Sprint2Conversation[]> {
    return request.get<never, Sprint2Conversation[]>(`/evaluation-tasks/${taskId}/conversations`);
  },
  async getConversation(conversationId: string): Promise<Sprint2Conversation> {
    return request.get<never, Sprint2Conversation>(`/conversations/${conversationId}`);
  },
  async evaluateTask(taskId: string): Promise<EvaluationRunResult> {
    return request.post<never, EvaluationRunResult>(`/evaluation-tasks/${taskId}/evaluate`, {});
  },
  async getEvaluationResults(taskId: string): Promise<EvaluationResult[]> {
    return request.get<never, EvaluationResult[]>(`/evaluation-tasks/${taskId}/evaluation-results`);
  },
  async getCheckResults(conversationId: string): Promise<CheckResult[]> {
    return request.get<never, CheckResult[]>(`/conversations/${conversationId}/check-results`);
  },
  async getEvidenceItems(conversationId: string): Promise<EvidenceItem[]> {
    return request.get<never, EvidenceItem[]>(`/conversations/${conversationId}/evidence-items`);
  },
};
