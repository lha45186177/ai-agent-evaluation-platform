export interface AgentConfig {
  id: string;
  name: string;
  provider: 'openai_compatible';
  base_url: string;
  model_name: string;
  api_key_configured: boolean;
  system_prompt: string;
  temperature: number;
  timeout_seconds: number;
  archived_at: string | null;
  used_in_history: boolean;
  created_at: string;
  updated_at: string;
}

export interface AgentConfigPayload {
  name: string;
  provider: 'openai_compatible';
  base_url: string;
  model_name: string;
  api_key: string;
  system_prompt: string;
  temperature: number;
  timeout_seconds: number;
}

export interface AgentConfigTestResult {
  success: boolean;
  provider: string;
  model_name: string;
  message: string;
}
