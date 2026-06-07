import { mockModels, ModelConfig } from '../mock/models';

const delay = (ms: number) => new Promise((r) => setTimeout(r, ms));

export const modelApi = {
  async getModels(): Promise<ModelConfig[]> {
    await delay(300);
    return [...mockModels];
  },
  async getModelById(id: string): Promise<ModelConfig | undefined> {
    await delay(200);
    return mockModels.find((m) => m.id === id);
  },
  async getDefaultModel(): Promise<ModelConfig | undefined> {
    await delay(200);
    return mockModels.find((m) => m.is_default);
  },
};
