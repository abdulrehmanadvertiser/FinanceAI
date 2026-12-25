import { useEffect, useState } from 'react'
import { Cell, Pie, PieChart, ResponsiveContainer } from 'recharts'
import { api, CATEGORY_COLORS, money } from '../api'
import BreakdownPanel from '../components/BreakdownPanel'
import { Button, Card, ErrorBox, Icon, PageTitle } from '../components/ui'
import { daysBetween, previousRange, rangeLabel, shortDate } from '../dateRange'

// ---- small pieces ------------------------------------------------------------

const colorOf = (category) => CATEGORY_COLORS[category] || CATEGORY_COLORS.Other
const signed = (n) => (n < 0 ? '- ' : '') + money(Math.abs(n))

function shortDay(iso, withWeekday = false) {                  // "2026-12-23" -> "23 Dec"
  const [y, m, d] = iso.split('-').map(Number)
  return new Date(y, m - 1, d).toLocaleDateString('en-GB',
    { day: 'numeric', month: 'short', ...(withWeekday && { weekday: 'short' }) })
}

function changeText(change, hasPrevious) {                     // 0.07 -> "7% more than the previous period"
  if (!hasPrevious) return 'Nothing to compare'
  if (change === null || change === undefined) return 'Nothing to compare in the previous period'
  const pct = Math.round(Math.abs(change) * 100)
  if (pct === 0) return 'Same as the previous period'
  return `${pct}% ${change > 0 ? 'more' : 'less'} than the previous period`
}

function netText(net, prev) {
  if (!prev) return 'Received minus spent'
  if (!prev.transactions) return 'Received minus spent'
  const diff = net - prev.net
  if (Math.round(diff) === 0) return 'Same as the previous period'
  return `${money(Math.abs(diff))} ${diff > 0 ? 'more' : 'less'} than the previous period`
}

const pctChange = (now, before) => (before ? (now - before) / before : null)

function Tile({ label, value, note, icon, hot, onOpen }) {
  const body = (
    <>
      <div className="flex items-start justify-between gap-2">
        <span className="text-[15px] font-medium leading-snug">{label}</span>
        <span className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full ${hot ? 'bg-white/30' : 'bg-line'}`}>
          <Icon name={icon} className="h-4 w-4" />
        </span>
      </div>
      <div>
        <div className={`break-words text-2xl font-semibold leading-tight tracking-tight sm:text-[27px] ${hot ? 'text-white' : ''}`}>{value}</div>
        <div className={`mt-1 text-[13px] ${hot ? '' : 'text-muted'}`}>{note}</div>
      </div>
    </>
  )
  const base = `flex min-h-36 min-w-0 flex-col justify-between gap-4 rounded-[20px] p-3.5 text-left sm:p-4 ${hot ? 'bg-brand' : 'bg-panel'}`
  return (
    <button type="button" onClick={onOpen} className={`${base} transition-colors hover:brightness-95`} aria-label={`${label}: ${value}. Show details`}>
      {body}
    </button>
  )
}

function niceTop(max) {                                         // round the axis up: 8650 -> 9000
  if (max <= 0) return 300
  const unit = 10 ** Math.floor(Math.log10(max))
  return [1.2, 1.5, 1.8, 2.4, 3, 4.5, 6, 7.5, 9, 12].map((k) => k * unit).find((v) => v >= max)
}

const axisLabel = (v) => (v >= 1000 ? `${+(v / 1000).toFixed(1)}k` : String(Math.round(v)))

// bars: [{ key, title, short, expense }] - one bar per day, or per month for long periods
function SpendingBars({ bars, title }) {
  const [picked, setPicked] = useState(null)
  if (!bars.length) return null
  const highest = bars.reduce((a, b) => (b.expense > a.expense ? b : a), bars[0])
  const selected = bars.find((d) => d.key === picked) || highest
  const top = niceTop(highest.expense)
  const every = Math.max(1, Math.ceil(bars.length / 8))
  return (
    <Card className="md:col-span-2 min-[74rem]:col-span-1">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold tracking-tight">{title}</h2>
          <p className="text-sm text-muted">Tap a bar</p>
        </div>
        <div className="text-right" aria-live="polite">
          <div className="text-[13px] text-muted">{selected.title}</div>
          <div className="text-xl font-semibold tracking-tight">{money(selected.expense)}</div>
        </div>
      </div>
      <div className="mt-4 rounded-[20px] bg-panel px-3 pb-3 pt-5 sm:px-4">
        <div className="flex gap-2">
          <div className="relative h-48 w-9 shrink-0 text-xs text-muted" aria-hidden="true">
            {[1, 2 / 3, 1 / 3, 0].map((f) => (
              <span key={f} className="absolute left-0 translate-y-1/2" style={{ bottom: `${f * 100}%` }}>{axisLabel(top * f)}</span>
            ))}
          </div>
          <div className="relative h-48 min-w-0 flex-1">
            {[1, 2 / 3, 1 / 3].map((f) => (
              <span key={f} className="absolute inset-x-0 border-t border-line" style={{ bottom: `${f * 100}%` }} />
            ))}
            <div className="absolute inset-0 flex">
              {bars.map((d) => (
                <button key={d.key} onClick={() => setPicked(d.key)} aria-pressed={d.key === selected.key}
                  aria-label={`${d.title}, ${money(d.expense)}`} title={`${d.title}: ${money(d.expense)}`}
                  className="group flex h-full min-w-0 flex-1 items-end px-px">
                  <span className={`w-full rounded-t ${d.key === selected.key ? 'bg-ink'
                    : d.expense ? 'bg-brand group-hover:bg-brand-deep' : 'bg-[#d9d8d3]'}`}
                    style={{ height: d.expense ? `max(4px, ${(d.expense / top) * 100}%)` : 3 }} />
                </button>
              ))}
            </div>
          </div>
        </div>
        <div className="mt-2 flex pl-11 text-xs text-muted" aria-hidden="true">
          {bars.map((d, i) => (
            <span key={d.key} className="flex min-w-0 flex-1 justify-center">
              <span className="whitespace-nowrap">{i % every === 0 ? d.short : ''}</span>
            </span>
          ))}
        </div>
      </div>
    </Card>
  )
}

function Categories({ items, total }) {
  return (
    <Card title="Spending by category">
      {items.length === 0 ? <p className="text-sm text-muted">No spending in this period.</p> : (
        <>
          <div className="relative mx-auto mb-5 h-44 w-44" role="img" aria-label="Spending by category, listed below">
            <ResponsiveContainer>
              <PieChart accessibilityLayer={false}>
                <Pie data={items} dataKey="amount" nameKey="category" innerRadius={57} outerRadius={86}
                  startAngle={90} endAngle={-270} stroke="#fff" strokeWidth={2} isAnimationActive={false}>
                  {items.map((c) => <Cell key={c.category} fill={colorOf(c.category)} />)}
                </Pie>
              </PieChart>
            </ResponsiveContainer>
            <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
              <span className="text-xs text-muted">Spent</span>
              <span className="text-[17px] font-semibold tracking-tight">{money(total)}</span>
            </div>
          </div>
          <ul className="space-y-2.5 text-[15px]">
            {items.map((c) => (
              <li key={c.category} className="flex items-center gap-2.5">
                <span className="h-2.5 w-2.5 shrink-0 rounded-[3px]" style={{ background: colorOf(c.category) }} />
                <span className="min-w-0 flex-1 truncate">{c.category}</span>
                <span className="whitespace-nowrap font-medium tabular-nums">{money(c.amount)}</span>
                <span className="w-9 text-right tabular-nums text-muted">{(c.share * 100).toFixed(0)}%</span>
              </li>
            ))}
          </ul>
        </>
      )}
    </Card>
  )
}

function TopPayees({ items }) {
  return (
    <Card title="Who you paid most">
      {items.length === 0 ? <p className="text-sm text-muted">No payments in this period.</p> : (
        <ol className="divide-y divide-line border-t border-line">
          {items.map((p, i) => (
            <li key={p.counterparty} className="flex items-center gap-3 py-3">
              <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-panel text-[13px] font-semibold">{i + 1}</span>
              <div className="min-w-0 flex-1">
                <div className="truncate text-[15px] font-medium" title={p.counterparty}>{p.counterparty}</div>
                <div className="text-[13px] text-muted">{p.count} payment{p.count === 1 ? '' : 's'}</div>
              </div>
              <span className="whitespace-nowrap text-[15px] font-semibold tabular-nums">{money(p.amount)}</span>
            </li>
          ))}
        </ol>
      )}
    </Card>
  )
}

function Recent({ items }) {
  return (
    <Card title="Recent transactions" className="md:col-span-2 min-[74rem]:col-span-1">
      <ul className="divide-y divide-line border-t border-line">
        {items.map((t) => {
          const name = t.counterparty || t.note || t.category
          return (
            <li key={t.id} className="flex items-center gap-3 py-2.5">
              <span className="h-2.5 w-2.5 shrink-0 rounded-full" style={{ background: colorOf(t.category) }} />
              <div className="min-w-0 flex-1">
                <div className="truncate text-[15px] font-medium" title={name}>{name}</div>
                <div className="truncate text-[13px] text-muted">{[t.category, t.channel].filter(Boolean).join(', ')}</div>
              </div>
              <div className="whitespace-nowrap text-right">
                <div className={`text-[15px] font-semibold tabular-nums ${t.category === 'Self Transfer' ? 'text-muted'
                  : t.direction === 'credit' ? 'text-positive' : ''}`}>
                  {t.direction === 'credit' ? '+' : '-'} {money(t.amount)}
                </div>
                <div className="text-[13px] text-muted">{t.txn_date ? shortDay(t.txn_date) : ''}</div>
              </div>
            </li>
          )
        })}
      </ul>
    </Card>
  )
}

// ---- data for the chosen period ---------------------------------------------

// Long periods (more than about two months, or "Maximum") are shown per month, others per day.
function barsFor(range, series) {
  if (!range.start || daysBetween(range.start, range.end) > 62) {
    return series.map((p) => {
      const [y, m] = p.period.split('-').map(Number)
      const title = new Date(y, m - 1, 1).toLocaleDateString('en-GB', { month: 'long', year: 'numeric' })
      return { key: p.period, title, short: new Date(y, m - 1, 1).toLocaleDateString('en-GB', { month: 'short' }), expense: p.expense }
    })
  }
  const byDay = Object.fromEntries(series.map((d) => [d.period, d]))
  const days = daysBetween(range.start, range.end)
  return Array.from({ length: days }, (_, i) => {
    const [y, m, d0] = range.start.split('-').map(Number)
    const date = new Date(y, m - 1, d0 + i)
    const key = `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`
    return { key, title: shortDay(key, true), short: i === 0 || (i + 1) % 5 === 0 ? String(date.getDate()) : '',
      expense: byDay[key]?.expense || 0 }
  })
}

// ---- page --------------------------------------------------------------------

export default function Dashboard({ goTo, range }) {
  const [data, setData] = useState(null)              // everything shown belongs to data.key
  const [error, setError] = useState(null)
  const [detail, setDetail] = useState(null)          // tile whose details are open
  const key = `${range.preset}:${range.start}:${range.end}`

  useEffect(() => {
    let current = true                                // ignore answers for a period the user already left
    const prev = previousRange(range)
    const long = !range.start || daysBetween(range.start, range.end) > 62
    setError(null)
    Promise.all([
      api.summary({ start: range.start, end: range.end }),
      prev ? api.summary({ start: prev.start, end: prev.end }) : null,
      api.timeseries({ start: range.start, end: range.end, granularity: long ? 'month' : 'day' }),
      api.list({ start: range.start, end: range.end, limit: 6 }),
    ])
      .then(([now, before, series, recent]) => {
        if (!current) return
        setData({ key, now, before, bars: barsFor(range, series), recent })
      })
      .catch((e) => { if (current) { setData(null); setError(e) } })
    return () => { current = false }
  }, [key]) // eslint-disable-line react-hooks/exhaustive-deps

  const label = rangeLabel(range)
  const m = data?.key === key ? data.now : null
  const before = data?.key === key ? data.before : null
  const used = m?.income ? Math.round((m.expense / m.income) * 100) : null
  const spanText = range.start ? `${shortDate(range.start)} – ${shortDate(range.end)}` : 'Every transaction you have saved'
  const ready = data?.key === key

  return (
    <div className="space-y-4 md:space-y-5">
      <PageTitle title={`Your money · ${label}`}>{spanText}</PageTitle>
      <ErrorBox error={error} />

      {!m && !error && <div className="h-72 animate-pulse rounded-3xl bg-white/60" role="status" aria-label="Loading" />}

      {m && m.transactions === 0 ? (
        <Card className="py-14 text-center">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-blush"><Icon name="sms" /></div>
          <p className="mt-4 text-lg font-semibold">No transactions in this period</p>
          <p className="mt-1 text-[15px] text-muted">Paste the SMS from your bank or wallet and they will show up here.</p>
          <Button className="mt-5" onClick={() => goTo('add')}>Add your bank SMS</Button>
        </Card>
      ) : m && (
        <div className={`space-y-4 transition-opacity ${ready ? '' : 'opacity-50'}`} aria-busy={!ready}>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 min-[74rem]:grid-cols-[1fr_1.08fr_1.12fr]">
            <Card className="flex flex-col gap-5">
              <div>
                <div className="text-[15px] text-muted">Net for this period</div>
                <div className="break-words text-[40px] font-semibold leading-tight tracking-[-0.04em] sm:text-5xl sm:leading-tight">{signed(m.net)}</div>
                <div className="text-sm text-muted">{netText(m.net, before)}</div>
              </div>
              <div className="grid grid-cols-2 gap-2">
                <Button className="min-h-12 px-3" onClick={() => goTo('add')}><Icon name="sms" className="h-[18px] w-[18px]" />Add SMS</Button>
                <Button className="min-h-12 px-3" variant="secondary" onClick={() => goTo('transactions')}>
                  <Icon name="list" className="h-[18px] w-[18px]" />Transactions
                </Button>
              </div>
              <div className="mt-auto rounded-[20px] bg-panel p-4">
                <div className="flex justify-between text-[15px] font-medium">
                  <span>Spent from received</span><span>{used === null ? 'None received' : `${used}%`}</span>
                </div>
                <div className="hatch mb-3 mt-3.5 h-3.5 overflow-hidden rounded-full">
                  <div className="h-full rounded-full bg-brand" style={{ width: `${Math.min(used ?? 0, 100)}%` }} />
                </div>
                <div className="flex justify-between text-[13px] text-muted">
                  <span>{money(m.expense)}</span><span>{money(m.income)}</span>
                </div>
              </div>
            </Card>

            <section aria-label="Totals" className="grid min-w-0 grid-cols-2 gap-2.5 rounded-3xl bg-white p-3">
              <Tile hot label="Spent" value={money(m.expense)} icon="out" onOpen={() => setDetail('spent')}
                note={changeText(pctChange(m.expense, before?.expense), !!before)} />
              <Tile label="Received" value={money(m.income)} icon="in" onOpen={() => setDetail('received')}
                note={changeText(pctChange(m.income, before?.income), !!before)} />
              <Tile label="Between own accounts" value={money(m.self_transfers)} icon="swap" onOpen={() => setDetail('self')}
                note="Not counted as spending" />
              <Tile label="Transactions" value={m.transactions} icon="list" onOpen={() => setDetail('transactions')}
                note="Saved in this period" />
            </section>

            <SpendingBars key={key} bars={data.bars} title={range.start && data.bars.length <= 62 ? 'Daily spending' : 'Monthly spending'} />
          </div>

          <div className="grid grid-cols-1 items-start gap-4 md:grid-cols-2 min-[74rem]:grid-cols-[1fr_1fr_1.2fr] min-[74rem]:items-stretch">
            <Categories items={m.by_category} total={m.expense} />
            <TopPayees items={m.top_counterparties} />
            <Recent items={data.recent} />
          </div>
        </div>
      )}

      {detail && <BreakdownPanel kind={detail} range={range} onClose={() => setDetail(null)} />}
    </div>
  )
}
