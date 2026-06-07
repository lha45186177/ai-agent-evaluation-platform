import { create } from 'zustand';
import { EvaluationTask } from '../types/task';
import { Conversation } from '../types/conversation';
import { EvaluationReport } from '../types/report';
import { mockTasks } from '../mock/tasks';
import { mockConversations } from '../mock/conversations';
import { mockReports } from '../mock/reports';

interface TaskStore {
  tasks: EvaluationTask[];
  conversations: Conversation[];
  reports: EvaluationReport[];
  selectedTaskId: string | null;
  selectedConversationId: string | null;
  setTasks: (tasks: EvaluationTask[]) => void;
  setConversations: (conversations: Conversation[]) => void;
  setReports: (reports: EvaluationReport[]) => void;
  selectTask: (id: string | null) => void;
  selectConversation: (id: string | null) => void;
  getTaskById: (id: string) => EvaluationTask | undefined;
  getConversationsByTaskId: (taskId: string) => Conversation[];
  getConversationById: (id: string) => Conversation | undefined;
  getReportByTaskId: (taskId: string) => EvaluationReport | undefined;
}

export const useTaskStore = create<TaskStore>((set, get) => ({
  tasks: mockTasks,
  conversations: mockConversations,
  reports: mockReports,
  selectedTaskId: null,
  selectedConversationId: null,

  setTasks: (tasks) => set({ tasks }),
  setConversations: (conversations) => set({ conversations }),
  setReports: (reports) => set({ reports }),
  selectTask: (id) => set({ selectedTaskId: id, selectedConversationId: null }),
  selectConversation: (id) => set({ selectedConversationId: id }),

  getTaskById: (id) => get().tasks.find((t) => t.id === id),
  getConversationsByTaskId: (taskId) => get().conversations.filter((c) => c.task_id === taskId),
  getConversationById: (id) => get().conversations.find((c) => c.id === id),
  getReportByTaskId: (taskId) => get().reports.find((r) => r.task_id === taskId),
}));
