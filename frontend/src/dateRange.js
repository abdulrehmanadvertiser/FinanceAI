// Date ranges for the dashboard, in the style of Meta Ads Manager:
// quick presets on the left, a calendar on the right, and "Maximum" = everything.
// Dates are plain "YYYY-MM-DD" strings in the phone's or laptop's own time zone.

const pad = (n) => String(n).padStart(2, '0')

export const isoOf = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
export const todayIso = () => isoOf(new Date())

export function addDays(iso, n) {
  const [y, m, d] = iso.split('-').map(Number)
  return isoOf(new Date(y, m - 1, d + n))
}

export function daysBetween(start, end) {                         // inclusive count of days
  const [y1, m1, d1] = start.split('-').map(Number)
  const [y2, m2, d2] = end.split('-').map(Number)
  return Math.round((Date.UTC(y2, m2 - 1, d2) - Date.UTC(y1, m1 - 1, d1)) / 86400000) + 1
}

export const PRESETS = [
  { id: 'today', label: 'Today' },
  { id: 'yesterday', label: 'Yesterday' },
  { id: 'last7', label: 'Last 7 days', days: 7 },
  { id: 'last14', label: 'Last 14 days', days: 14 },
  { id: 'last28', label: 'Last 28 days', days: 28 },
  { id: 'last30', label: 'Last 30 days', days: 30 },
  { id: 'max', label: 'Maximum' },
]

export function presetRange(id, today = todayIso()) {
  if (id === 'max') return { preset: 'max', start: null, end: null }
  if (id === 'today') return { preset: id, start: today, end: today }
  if (id === 'yesterday') {
    const y = addDays(today, -1)
    return { preset: id, start: y, end: y }
  }
  const p = PRESETS.find((x) => x.id === id)
  return { preset: id, start: addDays(today, -(p.days - 1)), end: today }
}

export function customRange(start, end) {
  return { preset: 'custom', start, end }
}

// The equal-length period right before the range, for "more / less than before" notes.
export function previousRange(range) {
  if (!range.start || !range.end) return null
  const n = daysBetween(range.start, range.end)
  const end = addDays(range.start, -1)
  return { preset: 'previous', start: addDays(end, -(n - 1)), end }
}

export function rangeLabel(range) {
  if (range.preset === 'max') return 'Maximum'
  const preset = PRESETS.find((p) => p.id === range.preset)
  if (preset) return preset.label
  return `${shortDate(range.start)} – ${shortDate(range.end)}`
}

export function shortDate(iso, withYear = true) {                  // "2026-12-23" -> "23 Dec 2026"
  const [y, m, d] = iso.split('-').map(Number)
  return new Date(y, m - 1, d).toLocaleDateString('en-GB',
    { day: 'numeric', month: 'short', ...(withYear && { year: 'numeric' }) })
}

export function isSameRange(a, b) {
  return a.start === b.start && a.end === b.end && a.preset === b.preset
}

const RECENT_KEY = 'financeai:recent-ranges'
export function recentRanges() {
  try { return JSON.parse(localStorage.getItem(RECENT_KEY)) || [] } catch { return [] }
}
export function rememberRange(range) {
  try {
    const list = [range, ...recentRanges().filter((r) => !isSameRange(r, range))].slice(0, 3)
    localStorage.setItem(RECENT_KEY, JSON.stringify(list))
  } catch { /* private browsing: just do not remember */ }
}
