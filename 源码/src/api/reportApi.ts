import { ReportMarkdownRead, TaskReport } from '../types/report';
import request from './request';

export const reportApi = {
  async generateReport(taskId: string): Promise<TaskReport> {
    return request.post<never, TaskReport>(`/evaluation-tasks/${taskId}/report`, {});
  },
  async getReportByTaskId(taskId: string): Promise<TaskReport> {
    return request.get<never, TaskReport>(`/evaluation-tasks/${taskId}/report`);
  },
  async getMarkdownByTaskId(taskId: string): Promise<ReportMarkdownRead> {
    return request.get<never, ReportMarkdownRead>(`/evaluation-tasks/${taskId}/report/markdown`);
  },
};
