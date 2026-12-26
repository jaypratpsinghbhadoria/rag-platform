
const BASE = (import.meta as any).env?.VITE_API_BASE_URL || '/api/v1';

export function getToken() { return localStorage.getItem('token') || ''; }
export function setToken(t: string) { localStorage.setItem('token', t); }
export function clearToken() { localStorage.removeItem('token'); }

async function request(path: string, options: RequestInit = {}) {
  const headers: any = { ...(options.headers || {}) };
  const token = getToken();
  if (token) headers['Authorization'] = `Bearer ${token}`;
  if (!(options.body instanceof FormData)) headers['Content-Type'] = 'application/json';
  const res = await fetch(`${BASE}${path}`, { ...options, headers });
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try { const data = await res.json(); msg = data.detail || data.message || JSON.stringify(data); } catch {}
    throw new Error(msg);
  }
  const ct = res.headers.get('content-type') || '';
  if (ct.includes('application/json')) return res.json();
  return res.text();
}

export const api = {
  login: (email: string, password: string) => request('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }),
  register: (email: string, password: string, full_name: string) => request('/auth/register', { method: 'POST', body: JSON.stringify({ email, password, full_name }) }),
  me: () => request('/auth/me'),
  overview: () => request('/analytics/overview'),
  queryStats: () => request('/analytics/queries'),
  listDocuments: () => request('/documents'),
  getDocument: (id: number) => request(`/documents/${id}`),
  getDocStatus: (id: number) => request(`/documents/${id}/status`),
  uploadDocuments: async (files: File[]) => {
    const fd = new FormData();
    files.forEach(f => fd.append('files', f));
    return request('/documents/upload', { method: 'POST', body: fd });
  },
  ingestUrl: (url: string, crawl: boolean) => request('/documents/ingest-url', { method: 'POST', body: JSON.stringify({ url, crawl, max_pages: 5, max_depth: 1 }) }),
  deleteDocument: (id: number) => request(`/documents/${id}`, { method: 'DELETE' }),
  reindexDocument: (id: number) => request(`/documents/${id}/reindex`, { method: 'POST' }),
  listSessions: () => request('/chat/sessions'),
  createSession: () => request('/chat/sessions', { method: 'POST' }),
  getMessages: (id: number) => request(`/chat/sessions/${id}/messages`),
  deleteSession: (id: number) => request(`/chat/sessions/${id}`, { method: 'DELETE' }),
  ask: (payload: any) => request('/chat/ask', { method: 'POST', body: JSON.stringify(payload) }),
  getRagConfig: () => request('/config/rag'),
  updateRagConfig: (payload: any) => request('/config/rag', { method: 'PUT', body: JSON.stringify(payload) }),
  runEvaluation: (payload: any) => request('/evaluation/run', { method: 'POST', body: JSON.stringify(payload) }),
  listEvaluations: () => request('/evaluation/runs'),
  getEvaluation: (id: number) => request(`/evaluation/runs/${id}`),
  health: () => request('/health'),
};
