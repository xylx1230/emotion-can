/**
 * 全局网络配置
 * 严禁在任何业务页面硬编码 127.0.0.1 / localhost / 局域网 IP。
 * 通过 .env 文件配置: VITE_API_BASE_URL=http://your-server:8000
 */
const envBase = (import.meta as any).env?.VITE_API_BASE_URL as string | undefined;
export const BACKEND_HOST = envBase ? new URL(envBase).hostname : 'localhost';
export const BACKEND_PORT = envBase ? Number(new URL(envBase).port) || 8000 : 8000;
export const BASE_URL = envBase || `http://${BACKEND_HOST}:${BACKEND_PORT}`;

export const TIMEOUT_MS = 20_000;
export const STREAM_TIMEOUT_MS = 600_000;

type ToastListener = (msg: string) => void;
const toastListeners = new Set<ToastListener>();
export function onToast(cb: ToastListener) { toastListeners.add(cb); return () => toastListeners.delete(cb); }
export function toast(msg: string) { toastListeners.forEach(fn => fn(msg)); }

export async function apiFetch(path: string, init: RequestInit = {}, timeoutMs = TIMEOUT_MS, silent = false): Promise<Response> {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  try {
    const res = await fetch(BASE_URL + path, { ...init, signal: ctrl.signal });
    if (!res.ok) {
      if (!silent) {
        if (res.status === 413) toast('图片超过 2MB 限制');
        else toast(`请求失败（${res.status}）`);
      }
      throw new Error(`HTTP ${res.status}`);
    }
    return res;
  } catch (e: any) {
    if (!silent) {
      if (e?.name === 'AbortError') toast('请求超时，请检查网络');
      else if (!/HTTP \d/.test(e?.message ?? '')) toast('无法连接情绪罐头，请检查网络');
    }
    throw e;
  } finally { clearTimeout(timer); }
}

export async function apiJson<T = any>(path: string, body: any, timeoutMs = TIMEOUT_MS, silent = false): Promise<T> {
  const res = await apiFetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }, timeoutMs, silent);
  const raw = await res.text();
  try {
    const data = JSON.parse(raw) as T;
    return data;
  } catch (e) {
    console.error('[apiJson] JSON解析失败:', path, raw);
    throw new Error(`JSON解析失败: ${raw.slice(0, 200)}`);
  }
}

export async function apiForm<T = any>(path: string, form: FormData, timeoutMs = TIMEOUT_MS): Promise<T> {
  const res = await apiFetch(path, { method: 'POST', body: form }, timeoutMs);
  const raw = await res.text();
  try {
    const data = JSON.parse(raw) as T;
    return data;
  } catch (e) {
    console.error('[apiForm] JSON解析失败:', path, raw);
    throw new Error(`JSON解析失败: ${raw.slice(0, 200)}`);
  }
}

/** SSE 标准格式解析器 —— 按 \n\n 分割，保留残缺数据 */
function parseSSE(raw: string): {
  events: Array<{ event?: string; data: string }>;
  leftover: string;
} {
  const events: Array<{ event?: string; data: string }> = [];
  // 按双换行分割完整事件
  const parts = raw.split('\n\n');
  // 最后一块可能是残缺的，保留到 leftover
  const leftover = parts.pop() || '';

  for (const part of parts) {
    const lines = part.split(/\r?\n/);
    const ev: { event?: string; data: string } = { data: '' };
    for (const line of lines) {
      if (line === '') continue;
      const colon = line.indexOf(':');
      if (colon <= 0) continue;
      const field = line.slice(0, colon).trim();
      const value = line.slice(colon + 1).trimStart();
      if (field === 'event') ev.event = value;
      else if (field === 'data') ev.data += value;
    }
    events.push(ev);
  }

  return { events, leftover };
}

export async function apiSSE(
  path: string,
  body: any,
  handlers: {
    onMessage: (data: string) => void;
    onError?: (e: Error) => void;
    onDone?: () => void;
  },
  timeoutMs = STREAM_TIMEOUT_MS,
): Promise<void> {
  const ctrl = new AbortController();
  let timedOut = false;
  const timer = setTimeout(() => { timedOut = true; ctrl.abort(); }, timeoutMs);
  try {
    const res = await fetch(BASE_URL + path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
      body: JSON.stringify(body),
      signal: ctrl.signal,
    });
    if (!res.ok || !res.body) { toast(`请求失败（${res.status}）`); throw new Error(`HTTP ${res.status}`); }
    const reader = res.body.getReader();
    const decoder = new TextDecoder('utf-8');
    let buf = '';
    for (;;) {
      const { value, done } = await reader.read();
      if (done) {
        // 流结束时，尝试解析缓冲区中剩余的数据
        if (buf.trim()) {
          const { events } = parseSSE(buf + '\n\n');
          for (const ev of events) {
            if (ev.event === 'done') { handlers.onDone?.(); return; }
            if (ev.event === 'error') { throw new Error(ev.data); }
            if (ev.event === 'message' || !ev.event) {
              try {
                handlers.onMessage(ev.data);
              } catch (parseErr) {
                console.error('[apiSSE] 单条消息处理失败:', ev.data, parseErr);
              }
            }
          }
        }
        break;
      }
      buf += decoder.decode(value, { stream: true });
      const { events, leftover } = parseSSE(buf);
      buf = leftover;
      for (const ev of events) {
        if (ev.event === 'done') { handlers.onDone?.(); return; }
        if (ev.event === 'error') { throw new Error(ev.data); }
        if (ev.event === 'message' || !ev.event) {
          try {
            handlers.onMessage(ev.data);
          } catch (parseErr) {
            console.error('[apiSSE] 单条消息处理失败:', ev.data, parseErr);
            // 不 throw，继续下一条
          }
        }
      }
    }
    handlers.onDone?.();
  } catch (e: any) {
    if (e?.name === 'AbortError') {
      if (timedOut) toast('请求超时，请检查网络');
      else toast('罐罐连接中断，请重试'); // ✨ 后端主动断开，不是超时
    }
    else if (!/HTTP \d/.test(e?.message ?? '')) toast('无法连接情绪罐头，请检查网络');
    handlers.onError?.(e as Error);
    throw e;
  } finally { clearTimeout(timer); }
}
