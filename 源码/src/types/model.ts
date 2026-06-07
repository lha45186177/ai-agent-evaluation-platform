export interface ModelConfigStatus {
  configured: boolean;
  provider: string;
  base_url_configured: boolean;
  model_name?: string | null;
}

export interface ModelConfigTestResult {
  configured: boolean;
  success: boolean;
  provider: string;
  model_name?: string | null;
  message: string;
}
