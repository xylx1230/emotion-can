import { Preferences } from '@capacitor/preferences';
import { apiForm, apiJson } from '@/config/network';

export const LLM_CONFIG_KEY = 'can_llm_config';
export const DEFAULT_LLM_CONFIG = {
  apiKey: import.meta.env.VITE_DEFAULT_LLM_API_KEY || '',
  baseUrl: import.meta.env.VITE_DEFAULT_LLM_BASE_URL || 'https://api.example.com/v1',
  apiProtocol: import.meta.env.VITE_DEFAULT_LLM_PROTOCOL || 'anthropic',
  model: import.meta.env.VITE_DEFAULT_LLM_MODEL || 'claude-sonnet-4-20250514',
} as const;

export interface LLMConfigPayload {
  apiKey: string;
  baseUrl: string;
  apiProtocol: string;
  model: string;
}

export interface ChatResp {
  day: string; sealed: boolean;
  text_id?: number; image_id?: number;
  image_path?: string; vision_desc?: string; created_at: number;
}

export async function postChatText(text: string): Promise<ChatResp> {
  const fd = new FormData(); fd.append('text', text);
  return apiForm<ChatResp>('/api/chat', fd);
}

export async function postChatImage(blob: Blob, filename = 'img.jpg'): Promise<ChatResp> {
  const fd = new FormData(); fd.append('image', blob, filename);
  return apiForm<ChatResp>('/api/chat', fd);
}

export async function clearToday(logs?: string[], llmConfig?: LLMConfigPayload, silent = false): Promise<{ ok: boolean }> {
  return apiJson('/api/clear-today', { logs, llm_config: llmConfig }, 20_000, silent);
}

export async function testLLMConnection(config: LLMConfigPayload): Promise<{ ok: boolean; model: string; message?: string }> {
  return apiJson('/api/test-llm', config, 15_000);
}

export async function loadLLMConfig(): Promise<LLMConfigPayload> {
  try {
    const { value } = await Preferences.get({ key: LLM_CONFIG_KEY });
    if (!value) return { ...DEFAULT_LLM_CONFIG };
    const parsed = JSON.parse(value || '{}');
    return {
      apiKey: String(parsed.apiKey || DEFAULT_LLM_CONFIG.apiKey).trim(),
      baseUrl: String(parsed.baseUrl || DEFAULT_LLM_CONFIG.baseUrl).trim(),
      apiProtocol: String(parsed.apiProtocol || DEFAULT_LLM_CONFIG.apiProtocol).trim().toLowerCase(),
      model: String(parsed.model || DEFAULT_LLM_CONFIG.model).trim(),
    };
  } catch {
    return { ...DEFAULT_LLM_CONFIG };
  }
}

export async function extractMemory(logs?: string[], llmConfig?: LLMConfigPayload, silent = false): Promise<{ tags: string[] }> {
  return apiJson('/api/extract-memory', { logs, llm_config: llmConfig }, 20_000, silent);
}

export { apiSSE } from '@/config/network';
