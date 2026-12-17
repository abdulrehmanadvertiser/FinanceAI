import { useEffect, useState } from 'react'
import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api, CATEGORY_COLORS, money, monthRange, thisMonth } from '../api'
import { Button, Card, ErrorBox, inputClass } from '../components/ui'

function Stat({ label, value, change, invert, tone }) {
  // invert: for expenses, going UP is bad (red)
  let changeEl = null
  if (change !== null && change !== undefined) {
    const up = change > 0
    const good = invert ? !up : up
    changeEl = (
      <span className={`text-xs font-medium ${good ? 'text-emerald-600' : 'text-red-600'}`}>
        {up ? '▲' : '▼'} {Math.abs(change * 100).toFixed(0)}% vs last month
      </span>
    )
  }
  return (
    <Card>
      <div className="text-sm text-slate-500">{label}</div>
      <div className={`mt-1 text-2xl font-semibold ${tone || ''}`}>{money(value)}</div>
      <div className="mt-1 h-4">{changeEl}</div>
    </Card>
  )
}

export default function Dashboard({ goTo }) {
  const [month, setMonth] = useState(thisMonth())
  const [overview, setOverview] = useState(null)
  const [daily, setDaily] = useState([])
  const [error, setError] = useState(null)

  useEffect(() => {
    const { start, end } = monthRange(month)
    setError(null)
    Promise.all([api.overview(start), api.timeseries({ start, end, granularity: 'day' })])
      .then(([o, ts]) => {
        setOverview(o)
        const byDay = Object.fromEntries(ts.map((d) => [d.period, d]))
        const days = Number(end.slice(8))
        setDaily(Array.from({ length: days }, (_, i) => {
          const iso = `${month}-${String(i + 1).padStart(2, '0')}`
          return { day: String(i + 1), expense: byDay[iso]?.expense || 0, income: byDay[iso]?.income || 0 }
        }))
      })
      .catch(setError)
  }, [month])

  const m = overview?.this_month
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold">Dashboard</h1>
          <p className="text-sm text-slate-500">All figures are calculated from your saved transactions.</p>
        </div>
        <input type="month" value={month} onChange={(e) => setMonth(e.target.value)} className={inputClass} />
      </div>
      <ErrorBox error={error} />

      {m && m.transactions === 0 ? (
        <Card className="py-12 text-center">
          <p className="text-slate-600">No transactions in this month yet.</p>
          <Button className="mt-4" onClick={() => goTo('add')}>Add your bank SMS</Button>
        </Card>
      ) : m && (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Stat label="Spent" value={m.expense} change={overview.expense_change} invert tone="text-red-600" />
            <Stat label="Received" value={m.income} change={overview.income_change} tone="text-emerald-600" />
            <Stat label="Net" value={m.net} tone={m.net < 0 ? 'text-red-600' : 'text-slate-900'} />
            <Stat label="Between own accounts" value={m.self_transfers} tone="text-slate-500" />
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-5">
            <Card title="Daily spending" className="lg:col-span-3">
              <div className="h-64">
                <ResponsiveContainer>
                  <BarChart data={daily}>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                    <XAxis dataKey="day" tick={{ fontSize: 11 }} interval={1} />
                    <YAxis tick={{ fontSize: 12 }} tickFormatter={(v) => (v >= 1000 ? `${v / 1000}k` : v)} />
                    <Tooltip formatter={(v) => money(v)} labelFormatter={(d) => `Day ${d}`} />
                    <Bar dataKey="expense" name="Spent" fill="#6366f1" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>

            <Card title="Spending by category" className="lg:col-span-2">
              <div className="h-40">
                <ResponsiveContainer>
                  <PieChart>
                    <Pie data={m.by_category} dataKey="amount" nameKey="category" innerRadius={45} outerRadius={70} paddingAngle={2}>
                      {m.by_category.map((c) => <Cell key={c.category} fill={CATEGORY_COLORS[c.category] || '#78716c'} />)}
                    </Pie>
                    <Tooltip formatter={(v) => money(v)} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <ul className="mt-3 space-y-1.5 text-sm">
                {m.by_category.map((c) => (
                  <li key={c.category} className="flex items-center justify-between">
                    <span className="flex items-center gap-2">
                      <span className="h-2.5 w-2.5 rounded-full" style={{ background: CATEGORY_COLORS[c.category] }} />
                      {c.category}
                    </span>
                    <span className="tabular-nums text-slate-600">{money(c.amount)} · {(c.share * 100).toFixed(0)}%</span>
                  </li>
                ))}
              </ul>
            </Card>
          </div>

          <Card title="Who you paid most">
            {m.top_counterparties.length === 0 ? <p className="text-sm text-slate-500">No payments.</p> : (
              <ul className="divide-y divide-slate-100 text-sm">
                {m.top_counterparties.map((p) => (
                  <li key={p.counterparty} className="flex justify-between py-2">
                    <span>{p.counterparty} <span className="text-slate-400">· {p.count}×</span></span>
                    <span className="tabular-nums font-medium">{money(p.amount)}</span>
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </>
      )}
    </div>
  )
}
