import { useEffect, useState } from 'react'
import { api, CATEGORY_COLORS, money, monthRange, thisMonth } from '../api'
import { Button, Card, ErrorBox, inputClass, SourceChip } from '../components/ui'

export default function Transactions() {
  const [month, setMonth] = useState(thisMonth())
  const [category, setCategory] = useState('')
  const [q, setQ] = useState('')
  const [rows, setRows] = useState([])
  const [cats, setCats] = useState([])
  const [error, setError] = useState(null)

  useEffect(() => { api.categories().then(setCats).catch(setError) }, [])

  function load() {
    const range = month ? monthRange(month) : {}
    api.list({ ...range, category, q }).then(setRows).catch(setError)
  }
  useEffect(load, [month, category])        // search runs on Enter / button

  async function changeCategory(t, newCat) {
    try {
      const updated = await api.update(t.id, { category: newCat })
      setRows(rows.map((r) => (r.id === t.id ? updated : r)))
    } catch (e) { setError(e) }
  }

  async function remove(t) {
    if (!window.confirm(`Delete ${money(t.amount)} – ${t.counterparty || t.note || t.category}? This cannot be undone.`)) return
    try { await api.remove(t.id); setRows(rows.filter((r) => r.id !== t.id)) } catch (e) { setError(e) }
  }

  const total = rows.reduce((s, t) => s + (t.category === 'Self Transfer' ? 0 : t.direction === 'debit' ? -t.amount : t.amount), 0)

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold">Transactions</h1>
          <p className="text-sm text-slate-500">Wrong category? Change it in the list – the correction is remembered as yours.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <input type="month" value={month} onChange={(e) => setMonth(e.target.value)} className={inputClass} />
          <select value={category} onChange={(e) => setCategory(e.target.value)} className={inputClass}>
            <option value="">All categories</option>
            {cats.map((c) => <option key={c}>{c}</option>)}
          </select>
          <form onSubmit={(e) => { e.preventDefault(); load() }} className="flex gap-2">
            <input placeholder="Search name or text" value={q} onChange={(e) => setQ(e.target.value)} className={inputClass} />
            <Button variant="secondary" type="submit">Search</Button>
          </form>
        </div>
      </div>
      <ErrorBox error={error} />

      <Card className="overflow-x-auto p-0">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
            <tr><th className="px-4 py-3">Date</th><th className="px-4">Counterparty</th><th className="px-4 text-right">Amount</th>
              <th className="px-4">Category</th><th className="px-4">Channel</th><th className="px-4"></th></tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {rows.length === 0 && <tr><td colSpan={6} className="px-4 py-10 text-center text-slate-500">No transactions found.</td></tr>}
            {rows.map((t) => (
              <tr key={t.id} className="hover:bg-slate-50" title={t.raw_text || t.note || ''}>
                <td className="whitespace-nowrap px-4 py-2.5">{t.txn_date || '–'} <span className="text-xs text-slate-400">{t.txn_time?.slice(0, 5)}</span></td>
                <td className="px-4">
                  {t.counterparty || <span className="text-slate-400">{t.note || '–'}</span>}
                  {t.source === 'manual' && <span className="ml-2 text-xs text-slate-400">manual</span>}
                </td>
                <td className={`px-4 text-right font-medium tabular-nums ${t.category === 'Self Transfer' ? 'text-slate-400'
                  : t.direction === 'credit' ? 'text-emerald-600' : 'text-red-600'}`}>
                  {t.direction === 'credit' ? '+' : '−'}{money(t.amount)}
                </td>
                <td className="px-4">
                  <div className="flex items-center gap-2">
                    <span className="h-2.5 w-2.5 rounded-full" style={{ background: CATEGORY_COLORS[t.category] }} />
                    <select value={t.category} onChange={(e) => changeCategory(t, e.target.value)}
                      className="rounded border-0 bg-transparent py-1 text-sm hover:bg-slate-100">
                      {cats.map((c) => <option key={c}>{c}</option>)}
                    </select>
                    <SourceChip source={t.category_source} />
                    {t.category_source === 'model' && t.category_confidence < 0.5 &&
                      <span className="rounded bg-amber-50 px-1.5 py-0.5 text-[11px] font-medium text-amber-700"
                            title={`Model was only ${(t.category_confidence * 100).toFixed(0)}% sure`}>check?</span>}
                  </div>
                </td>
                <td className="px-4 text-xs text-slate-500">{t.channel || ''}</td>
                <td className="px-4 text-right"><Button variant="danger" className="px-2 py-1" onClick={() => remove(t)}>Delete</Button></td>
              </tr>
            ))}
          </tbody>
          {rows.length > 0 && (
            <tfoot className="border-t border-slate-200 bg-slate-50 text-sm">
              <tr><td className="px-4 py-3 text-slate-500" colSpan={2}>{rows.length} transactions (net, without self transfers)</td>
                <td className={`px-4 text-right font-semibold tabular-nums ${total < 0 ? 'text-red-600' : 'text-emerald-600'}`}>{money(total)}</td>
                <td colSpan={3}></td></tr>
            </tfoot>
          )}
        </table>
      </Card>
    </div>
  )
}
