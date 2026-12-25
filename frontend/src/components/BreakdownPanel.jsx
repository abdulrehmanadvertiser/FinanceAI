// Opens when a dashboard tile is tapped: every transaction behind that number,
// grouped by day, by month, or as one group for the whole selected period.
import { useEffect, useState } from 'react'
import { api, money, monthName } from '../api'
import { rangeLabel } from '../dateRange'
import { ErrorBox, Icon } from './ui'

const GROUPS = [{ id: 'day', label: 'By day' }, { id: 'month', label: 'By month' }, { id: 'all', label: 'All time' }]

function groupLabel(group, key, range) {
  if (group === 'all') return rangeLabel(range)
  if (group === 'month') return key === 'unknown' ? 'No date' : monthName(key)
  if (key === 'unknown') return 'No date'
  const [y, m, d] = key.split('-').map(Number)
  return new Date(y, m - 1, d).toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric' })
}

export default function BreakdownPanel({ kind, range, onClose }) {
  const [group, setGroup] = useState('day')
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const [open, setOpen] = useState({})               // which groups are expanded

  useEffect(() => {
    let current = true
    setError(null)
    api.breakdown({ kind, group, start: range.start, end: range.end })
      .then((d) => {
        if (!current) return
        setData(d)
        // open the first group by default so the details are visible straight away
        setOpen(d.groups.length ? { [d.groups[0].key]: true } : {})
      })
      .catch((e) => { if (current) { setData(null); setError(e) } })
    return () => { current = false }
  }, [kind, group, range.start, range.end])

  useEffect(() => {
    const onKey = (e) => { if (e.key === 'Escape') onClose() }
    window.addEventListener('keydown', onKey)
    document.body.style.overflow = 'hidden'
    return () => { window.removeEventListener('keydown', onKey); document.body.style.overflow = '' }
  }, [onClose])

  const sign = (t) => (kind === 'spent' ? '-' : kind === 'received' ? '+' : t.direction === 'credit' ? '+' : '-')

  return (
    <div className="fixed inset-0 z-50 flex justify-end" role="dialog" aria-modal="true" aria-label={data?.title || 'Details'}>
      <div className="absolute inset-0 bg-ink/40" onClick={onClose} />
      <div className="relative flex h-full w-full max-w-2xl flex-col bg-canvas shadow-2xl">
        <div className="flex items-start justify-between gap-3 p-5 pb-3 sm:p-6">
          <div className="min-w-0">
            <p className="text-sm text-muted">{rangeLabel(range)}</p>
            <h2 className="text-2xl font-semibold tracking-tight">{data?.title || 'Details'}</h2>
            {data && <p className="mt-1 text-[15px]"><span className="font-semibold">{money(data.total)}</span>
              <span className="text-muted"> · {data.count} transaction{data.count === 1 ? '' : 's'}</span></p>}
          </div>
          <button onClick={onClose} aria-label="Close" className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-white hover:bg-panel">
            <span className="text-xl leading-none">×</span>
          </button>
        </div>

        <div className="px-5 sm:px-6">
          <div role="radiogroup" aria-label="Group by" className="inline-flex rounded-full bg-white p-1">
            {GROUPS.map((g) => (
              <button key={g.id} role="radio" aria-checked={group === g.id} onClick={() => setGroup(g.id)}
                className={`h-9 rounded-full px-4 text-sm font-medium ${group === g.id ? 'bg-ink text-white' : 'text-muted hover:text-ink'}`}>
                {g.label}
              </button>
            ))}
          </div>
        </div>

        <div className="mt-3 min-h-0 flex-1 overflow-y-auto px-5 pb-8 sm:px-6">
          <ErrorBox error={error} />
          {!data && !error && <div className="h-40 animate-pulse rounded-3xl bg-white/60" role="status" aria-label="Loading" />}
          {data && data.groups.length === 0 && (
            <p className="rounded-3xl bg-white p-6 text-center text-[15px] text-muted">Nothing here for this period.</p>
          )}
          {data && data.groups.map((g) => {
            const expanded = !!open[g.key]
            return (
              <section key={g.key} className="mb-3 overflow-hidden rounded-3xl bg-white">
                <button onClick={() => setOpen((o) => ({ ...o, [g.key]: !o[g.key] }))} aria-expanded={expanded}
                  className="flex w-full items-center gap-3 p-4 text-left hover:bg-panel/60">
                  <Icon name="down" className={`h-4 w-4 text-muted transition-transform ${expanded ? '' : '-rotate-90'}`} />
                  <span className="min-w-0 flex-1 truncate font-medium">{groupLabel(group, g.key, range)}</span>
                  <span className="text-[13px] text-muted">{g.count}</span>
                  <span className="whitespace-nowrap font-semibold tabular-nums">{money(g.total)}</span>
                </button>
                {expanded && (
                  <ul className="divide-y divide-line border-t border-line px-4">
                    {g.items.map((t) => (
                      <li key={t.id} className="flex items-center gap-3 py-3">
                        <div className="min-w-0 flex-1">
                          <div className="truncate text-[15px] font-medium">{t.counterparty || t.note || t.category}</div>
                          <div className="truncate text-[13px] text-muted">
                            {[t.category, t.time, group !== 'day' && t.date, t.channel].filter(Boolean).join(' · ')}
                          </div>
                        </div>
                        <span className={`whitespace-nowrap text-[15px] font-semibold tabular-nums ${sign(t) === '+' ? 'text-positive' : ''}`}>
                          {sign(t)} {money(t.amount)}
                        </span>
                      </li>
                    ))}
                  </ul>
                )}
              </section>
            )
          })}
        </div>
      </div>
    </div>
  )
}
