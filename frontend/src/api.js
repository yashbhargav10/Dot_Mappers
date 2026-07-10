// Central API client — all calls go through /api proxy to backend
const BASE = '/api';

async function apiFetch(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `HTTP ${res.status}`);
  }
  return res.json();
}

export const api = {
  health: () => apiFetch('/health'),
  query: (question) => apiFetch('/query', {
    method: 'POST',
    body: JSON.stringify({ question }),
  }),
  anomalies: (params = {}) => {
    const qs = new URLSearchParams(params).toString();
    return apiFetch(`/anomalies${qs ? '?' + qs : ''}`);
  },
  stats: () => apiFetch('/stats'),
  tickets: (params = {}) => {
    const qs = new URLSearchParams(
      Object.fromEntries(Object.entries(params).filter(([, v]) => v != null && v !== ''))
    ).toString();
    return apiFetch(`/tickets${qs ? '?' + qs : ''}`);
  },
};
