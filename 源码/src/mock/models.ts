export interface ModelConfig {
  id: string;
  name: string;
  endpoint_url: string;
  model_name: string;
  prompt_version: string;
  max_turns: number;
  timeout_seconds: number;
  is_default: boolean;
  enabled: boolean;
  status: 'connected' | 'disconnected' | 'error';
  last_test_at?: string;
  created_at: string;
}

export const mockModels: ModelConfig[] = [
  {
    id: 'model-001',
    name: '默认模型 (GPT-4)',
    endpoint_url: 'https://api.openai.com/v1/chat/completions',
    model_name: 'gpt-4-1106-preview',
    prompt_version: 'v1.0',
    max_turns: 12,
    timeout_seconds: 60,
    is_default: true,
    enabled: true,
    status: 'connected',
    last_test_at: '2025-05-20T10:00:00Z',
    created_at: '2025-05-15T00:00:00Z',
  },
  {
    id: 'model-002',
    name: '备用模型 (GPT-3.5)',
    endpoint_url: 'https://api.openai.com/v1/chat/completions',
    model_name: 'gpt-3.5-turbo-1106',
    prompt_version: 'v1.0',
    max_turns: 12,
    timeout_seconds: 30,
    is_default: false,
    enabled: true,
    status: 'connected',
    last_test_at: '2025-05-19T15:00:00Z',
    created_at: '2025-05-15T00:00:00Z',
  },
  {
    id: 'model-003',
    name: '内部测试模型',
    endpoint_url: 'http://internal-model:8080/predict',
    model_name: 'custom-7b',
    prompt_version: 'v2.0',
    max_turns: 10,
    timeout_seconds: 45,
    is_default: false,
    enabled: false,
    status: 'error',
    last_test_at: '2025-05-19T13:00:00Z',
    created_at: '2025-05-18T00:00:00Z',
  },
];
