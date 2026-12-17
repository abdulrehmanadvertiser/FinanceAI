// All calls to the FastAPI backend live here, so pages never build URLs by hand.

async function request(path, { method = 'GET', body } = {}) {
  const res = await fetch(path, {
    method,
    headers: body ? { 'Content-Type': 'application/json' } : {},
    body: body ? JSON.stringify(body) : undefined,
  })
  if (!res.ok) {
    let msg = `${res.status} ${res.statusText}`
    try {
      const j = await res.json()
      msg = typeof j.detail === 'string' ? j.detail : JSON.stringify(j.detail)
    } catch { /* not JSON */ }
    throw new Error(msg)
  }
  return res.status === 204 ? null : res.json()
}

const qs = (params = {}) =>
  '?' + new URLSearchParams(Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== ''))

export const api = {
  health: () => request('/health'),
  me: () => request('/api/me'),
  setMe: (name) => request('/api/me', { method: 'PUT', body: { name } }),
  categories: () => request('/api/categories'),
  parse: (text) => request('/api/messages/parse', { method: 'POST', body: { text } }),
  saveBulk: (texts) => request('/api/transactions/from-sms/bulk', { method: 'POST', body: { texts } }),
  addManual: (t) => request('/api/transactions', { method: 'POST', body: t }),
  list: (params) => request('/api/transactions' + qs(params)),
  update: (id, patch) => request(`/api/transactions/${id}`, { method: 'PATCH', body: patch }),
  remove: (id) => request(`/api/transactions/${id}`, { method: 'DELETE' }),
  overview: (refDate) => request('/api/reports/overview' + qs({ ref_date: refDate })),
  timeseries: (params) => request('/api/reports/timeseries' + qs(params)),
  ask: (question) => request('/api/assistant/ask', { method: 'POST', body: { question } }),
  dbInfo: () => request('/api/system/database'),
  backupNow: () => request('/api/system/backup', { method: 'POST' }),
  chats: () => request('/api/chats'),
  chat: (id) => request(`/api/chats/${id}`),
  chatAsk: (question, sessionId) => request('/api/chats/ask', { method: 'POST', body: { question, session_id: sessionId ?? null } }),
  chatRename: (id, title) => request(`/api/chats/${id}`, { method: 'PATCH', body: { title } }),
  chatDelete: (id) => request(`/api/chats/${id}`, { method: 'DELETE' }),
}

// ---- small shared helpers ---------------------------------------------------
export const money = (n) =>
  n === null || n === undefined ? '–' : 'Rs ' + Number(n).toLocaleString('en-PK', { maximumFractionDigits: 0 })

export const thisMonth = () => {                                             // "2026-12" (local time)
  const d = new Date()
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`
}

export function monthRange(month) {                                           // "2026-12" -> first/last day
  const [y, m] = month.split('-').map(Number)
  const last = new Date(y, m, 0).getDate()
  return { start: `${month}-01`, end: `${month}-${String(last).padStart(2, '0')}` }
}

// One colour per category, used by every chart and badge.
export const CATEGORY_COLORS = {
  Food: '#f97316', Transportation: '#0ea5e9', Shopping: '#a855f7', Healthcare: '#ef4444',
  Education: '#14b8a6', 'Bills and Utilities': '#eab308', Entertainment: '#ec4899',
  'Cash Withdrawal': '#64748b', Transfer: '#6366f1', 'Self Transfer': '#94a3b8',
  Income: '#22c55e', Other: '#78716c',
}

// Paste from WhatsApp adds "[17/12, 11:05 am] Name: " before each message - remove it.
export function splitMessages(raw) {
  return raw
    .split(/\r?\n/)
    .map((l) => l.replace(/^\[\d{1,2}\/\d{1,2},[^\]]*\]\s*[^:]{1,60}:\s*/, '').trim())
    .filter((l) => l.length >= 5)
}
