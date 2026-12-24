import { useEffect, useState } from 'react'
import { Cell, Pie, PieChart, ResponsiveContainer } from 'recharts'
import { api, CATEGORY_COLORS, money, monthName, monthRange, shiftMonth } from '../api'
import { Button, Card, ErrorBox, Icon, PageTitle } from '../components/ui'

// ---- small pieces ------------------------------------------------------------

const colorOf = (category) => CATEGORY_COLORS[category] || CATEGORY_COLORS.Other
const signed = (n) => (n < 0 ? '- ' : '') + money(Math.abs(n))

function shortDate(iso, withWeekday = false) {                 // "2026-12-23" -> "23 Dec"
  const [y, m, d] = iso.split('-').map(Number)
  return new Date(y, m - 1, d).toLocaleDateString('en-GB',
    { day: 'numeric', month: 'short', ...(withWeekday && { weekday: 'short' }) })
}

function changeText(change, previous) {                        // 0.07 -> "7% more than November"
  if (change === null || change === undefined) return `Nothing to compare in ${previous}`
  const pct = Math.round(Math.abs(change) * 100)
  if (pct === 0) return `Same as ${previous}`
  return `${pct}% ${change > 0 ? 'more' : 'less'} than ${previous}`
}

function netText(net, last, previous) {
  if (!last?.transactions) return 'Received minus spent'
  const diff = net - last.net
  if (Math.round(diff) === 0) return `Same as ${previous}`
  return `${money(Math.abs(diff))} ${diff > 0 ? 'more' : 'less'} than ${previous}`
}

function Tile({ label, value, note, icon, hot }) {
  return (
    <div className={`flex min-h-36 min-w-0 flex-col justify-between gap-4 rounded-[20px] p-3.5 sm:p-4 ${hot ? 'bg-brand' : 'bg-panel'}`}>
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
    </div>
  )
}

function niceTop(max) {                                         // round the axis up: 8650 -> 9000
  if (max <= 0) return 300
  const unit = 10 ** Math.floor(Math.log10(max))
  return [1.2, 1.5, 1.8, 2.4, 3, 4.5, 6, 7.5, 9, 12].map((k) => k * unit).find((v) => v >= max)
}

const axisLabel = (v) => (v >= 1000 ? `${+(v / 1000).toFixed(1)}k` : String(Math.round(v)))

function DailySpending({ daily }) {
  const [picked, setPicked] = useState(null)
  const highest = daily.reduce((a, b) => (b.expense > a.expense ? b : a), daily[0])
  const selected = daily.find((d) => d.date === picked) || highest
  const top = niceTop(highest.expense)
  return (
    <Card className="md:col-span-2 min-[74rem]:col-span-1">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold tracking-tight">Daily spending</h2>
          <p className="text-sm text-muted">Pick a day</p>
        </div>
        <div className="text-right" aria-live="polite">
          <div className="text-[13px] text-muted">{shortDate(selected.date, true)}</div>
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
              {daily.map((d) => (
                <button key={d.date} onClick={() => setPicked(d.date)} aria-pressed={d.date === selected.date}
                  aria-label={`${shortDate(d.date)}, ${money(d.expense)}`} title={`${shortDate(d.date)}: ${money(d.expense)}`}
                  className="group flex h-full min-w-0 flex-1 items-end px-px">
                  <span className={`w-full rounded-t ${d.date === selected.date ? 'bg-ink'
                    : d.expense ? 'bg-brand group-hover:bg-brand-deep' : 'bg-[#d9d8d3]'}`}
                    style={{ height: d.expense ? `max(4px, ${(d.expense / top) * 100}%)` : 3 }} />
                </button>
              ))}
            </div>
          </div>
        </div>
        <div className="mt-2 flex pl-11 text-xs text-muted" aria-hidden="true">
          {daily.map((d, i) => (
            <span key={d.date} className="flex min-w-0 flex-1 justify-center">
              <span className="whitespace-nowrap">{i === 0 || ((i + 1) % 5 === 0) ? i + 1 : ''}</span>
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
      {items.length === 0 ? <p className="text-sm text-muted">No spending in this month.</p> : (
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
      {items.length === 0 ? <p className="text-sm text-muted">No payments in this month.</p> : (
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
                <div className="text-[13px] text-muted">{t.txn_date ? shortDate(t.txn_date) : ''}</div>
              </div>
            </li>
          )
        })}
      </ul>
    </Card>
  )
}

// ---- page --------------------------------------------------------------------

export default function Dashboard({ goTo, month }) {
  const [data, setData] = useState(null)              // everything shown belongs to data.month
  const [error, setError] = useState(null)

  useEffect(() => {
    let current = true                                // ignore answers for a month the user already left
    const { start, end } = monthRange(month)
    setError(null)
    Promise.all([
      api.overview(start),
      api.timeseries({ start, end, granularity: 'day' }),
      api.list({ start, end, limit: 6 }),
    ])
      .then(([overview, series, recent]) => {
        if (!current) return
        const byDay = Object.fromEntries(series.map((d) => [d.period, d]))
        const daily = Array.from({ length: Number(end.slice(8)) }, (_, i) => {
          const date = `${month}-${String(i + 1).padStart(2, '0')}`
          return { date, expense: byDay[date]?.expense || 0 }
        })
        setData({ month, overview, daily, recent })
      })
      .catch((e) => { if (current) { setData(null); setError(e) } })
    return () => { current = false }
  }, [month])

  const name = monthName(month).split(' ')[0]
  const previous = monthName(shiftMonth(month, -1)).split(' ')[0]
  const ready = data?.month === month
  const m = data?.overview.this_month
  const used = m?.income ? Math.round((m.expense / m.income) * 100) : null
  return (
    <div className="space-y-4 md:space-y-5">
      <PageTitle title={`Your money in ${name}`}>Calculated from your saved transactions.</PageTitle>
      <ErrorBox error={error} />

      {!m && !error && <div className="h-72 animate-pulse rounded-3xl bg-white/60" role="status" aria-label="Loading" />}

      {m && m.transactions === 0 ? (
        <Card className="py-14 text-center">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-blush"><Icon name="sms" /></div>
          <p className="mt-4 text-lg font-semibold">No transactions in this month yet</p>
          <p className="mt-1 text-[15px] text-muted">Paste the SMS from your bank or wallet and they will show up here.</p>
          <Button className="mt-5" onClick={() => goTo('add')}>Add your bank SMS</Button>
        </Card>
      ) : m && (
        <div className={`space-y-4 transition-opacity ${ready ? '' : 'opacity-50'}`} aria-busy={!ready}>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 min-[74rem]:grid-cols-[1fr_1.08fr_1.12fr]">
            <Card className="flex flex-col gap-5">
              <div>
                <div className="text-[15px] text-muted">Net this month</div>
                <div className="break-words text-[40px] font-semibold leading-tight tracking-[-0.04em] sm:text-5xl sm:leading-tight">{signed(m.net)}</div>
                <div className="text-sm text-muted">{netText(m.net, data.overview.last_month, previous)}</div>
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
              <Tile hot label="Spent" value={money(m.expense)} note={changeText(data.overview.expense_change, previous)} icon="out" />
              <Tile label="Received" value={money(m.income)} note={changeText(data.overview.income_change, previous)} icon="in" />
              <Tile label="Between own accounts" value={money(m.self_transfers)} note="Not counted as spending" icon="swap" />
              <Tile label="Transactions" value={m.transactions} note="Saved in this month" icon="list" />
            </section>

            <DailySpending key={data.month} daily={data.daily} />
          </div>

          <div className="grid grid-cols-1 items-start gap-4 md:grid-cols-2 min-[74rem]:grid-cols-[1fr_1fr_1.2fr] min-[74rem]:items-stretch">
            <Categories items={m.by_category} total={m.expense} />
            <TopPayees items={m.top_counterparties} />
            <Recent items={data.recent} />
          </div>
        </div>
      )}
    </div>
  )
}
