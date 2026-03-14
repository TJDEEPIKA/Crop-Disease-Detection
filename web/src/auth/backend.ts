export type BackendUser = {
  id: number;
  identifier: string;
  display_name: string;
  role: 'user' | 'developer';
};

export type BackendAuthResponse = {
  token: string;
  user: BackendUser;
};

const KEY = 'backend_session_v1';
const BASE_KEY = 'api_base_url';

function baseUrl(): string {
  try {
    const saved = localStorage.getItem(BASE_KEY);
    if (saved && saved.trim()) return saved.trim();
  } catch {
    // ignore
  }
  const v = (import.meta.env as any)?.VITE_API_BASE_URL;
  return (typeof v === 'string' && v.trim()) ? v.trim() : 'http://localhost:8000';
}

export function getBackendBaseUrl(): string {
  return baseUrl();
}

export function setBackendBaseUrl(url: string): void {
  const v = (url || '').trim();
  if (!v) return;
  localStorage.setItem(BASE_KEY, v);
}

export function loadBackendSession(): BackendAuthResponse | null {
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as BackendAuthResponse;
    if (!parsed?.token || !parsed?.user?.identifier) return null;
    return parsed;
  } catch {
    return null;
  }
}

export function saveBackendSession(s: BackendAuthResponse | null): void {
  if (!s) {
    localStorage.removeItem(KEY);
    return;
  }
  localStorage.setItem(KEY, JSON.stringify(s));
}

async function postJson<T>(path: string, payload: unknown): Promise<T> {
  const res = await fetch(`${baseUrl()}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
    body: JSON.stringify(payload),
  });
  const text = await res.text();
  let data: any = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = null;
  }
  if (!res.ok) {
    throw new Error(String(data?.detail || text || `HTTP ${res.status}`));
  }
  return data as T;
}

export async function backendRegister(payload: { identifier: string; password: string; display_name?: string }): Promise<BackendAuthResponse> {
  return await postJson<BackendAuthResponse>('/auth/register', payload);
}

export async function backendLogin(payload: { identifier: string; password: string }): Promise<BackendAuthResponse> {
  return await postJson<BackendAuthResponse>('/auth/login', payload);
}
