const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1';

export function getToken(): string | null {
  return localStorage.getItem('pw_access_token');
}

export function setTokens(access: string, refresh?: string): void {
  localStorage.setItem('pw_access_token', access);
  if (refresh) localStorage.setItem('pw_refresh_token', refresh);
}

export function clearTokens(): void {
  localStorage.removeItem('pw_access_token');
  localStorage.removeItem('pw_refresh_token');
}

export class ApiError extends Error {
  status: number;
  code?: string;
  data?: any;
  constructor(message: string, status: number, code?: string, data?: any) {
    super(message);
    this.status = status;
    this.code = code;
    this.data = data;
  }
}

export async function apiRequest<T = any>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getToken();
  const headers = new Headers(options.headers || {});
  if (!(options.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (res.status === 401 && !path.includes('/auth/login')) {
    const refresh = localStorage.getItem('pw_refresh_token');
    if (refresh && !path.includes('/auth/refresh')) {
      const rRes = await fetch(`${API_BASE}/auth/refresh`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh_token: refresh }),
      });
      if (rRes.ok) {
        const data = await rRes.json();
        setTokens(data.access_token, data.refresh_token);
        headers.set('Authorization', `Bearer ${data.access_token}`);
        const retry = await fetch(`${API_BASE}${path}`, { ...options, headers });
        if (!retry.ok) {
          const err = await retry.json().catch(() => ({ detail: 'Request failed' }));
          throw new ApiError(err.detail || 'Request failed', retry.status);
        }
        return retry.json();
      }
    }
    clearTokens();
  }

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: `Request failed (${res.status})` }));
    let msg = `Request failed (${res.status})`;
    let code: string | undefined;
    if (Array.isArray(err.detail)) {
      msg = err.detail.map((d: any) => d.msg).join(', ');
    } else if (err.detail && typeof err.detail === 'object') {
      msg = err.detail.message || msg;
      code = err.detail.code;
    } else if (typeof err.detail === 'string') {
      msg = err.detail;
    }
    throw new ApiError(msg, res.status, code, err.detail);
  }

  if (res.status === 204) return undefined as T;
  return res.json();
}

export async function downloadFile(path: string, filename: string): Promise<void> {
  const token = getToken();
  const headers: Record<string, string> = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  const res = await fetch(`${API_BASE}${path}`, { headers });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Download failed' }));
    throw new ApiError(err.detail || 'Download failed', res.status);
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
