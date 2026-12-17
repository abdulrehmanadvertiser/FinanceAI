import { useEffect, useState } from 'react'
import { api, money, splitMessages } from '../api'
import { Button, Card, CategoryBadge, ErrorBox, inputClass, SourceChip } from '../components/ui'

const EXAMPLE = 'Rs 100.00 paid to DOST Shop, Till ID: 984774007 on 08/12/2026 at 19:36:50. Fee 0.00, TID: 412870150287 via QR Code.'

export default function AddMessages({ goTo }) {
  const [raw, setRaw] = useState('')
  const [preview, setPreview] = useState(null)
  const [saved, setSaved] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  const messages = splitMessages(raw)

  async function runPreview() {
    setBusy(true); setError(null); setSaved(null)
    try {
      setPreview(await Promise.all(messages.map((t) => api.parse(t).catch((e) => ({ error: e.message, raw_text: t })))))
    } catch (e) { setError(e) } finally { setBusy(false) }
  }

  async function saveAll() {
    setBusy(true); setError(null)
    try { setSaved(await api.saveBulk(messages)); setPreview(null); setRaw('') }
    catch (e) { setError(e) } finally { setBusy(false) }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Add bank / wallet SMS</h1>
        <p className="text-sm text-slate-500">
          Paste one or many messages (one per line). WhatsApp prefixes like “[17/12, 11:05 am] Name:” are removed automatically.
        </p>
      </div>

      <Card>
        <textarea value={raw} onChange={(e) => { setRaw(e.target.value); setPreview(null) }} rows={7}
          placeholder={EXAMPLE} className={`${inputClass} w-full font-mono text-xs`} />
        <div className="mt-3 flex flex-wrap items-center gap-3">
          <Button onClick={runPreview} disabled={busy || messages.length === 0}>Preview ({messages.length})</Button>
          <Button variant="secondary" onClick={saveAll} disabled={busy || messages.length === 0}>Save all</Button>
          {raw === '' && <button className="text-sm text-indigo-600 hover:underline" onClick={() => setRaw(EXAMPLE)}>Try an example</button>}
          {busy && <span className="text-sm text-slate-500">Working…</span>}
        </div>
      </Card>
      <ErrorBox error={error} />

      {saved && (
        <Card>
          <p className="text-sm">
            <b className="text-emerald-600">{saved.saved} saved</b> · {saved.duplicates} already existed (skipped) · {saved.failed} could not be read
          </p>
          {saved.results.filter((r) => r.error).map((r, i) => (
            <p key={i} className="mt-2 text-xs text-red-600">✗ {r.error}: <span className="font-mono">{r.text?.slice(0, 90)}</span></p>
          ))}
          <Button className="mt-4" variant="secondary" onClick={() => goTo('transactions')}>View transactions</Button>
        </Card>
      )}

      {preview && (
        <Card title="What the NLP pipeline understood (nothing saved yet)">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-xs uppercase text-slate-500">
                <tr><th className="py-2 pr-3">Amount</th><th className="pr-3">Date</th><th className="pr-3">Counterparty</th>
                  <th className="pr-3">Category</th><th className="pr-3">How each field was found</th></tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {preview.map((p, i) => p.error ? (
                  <tr key={i}><td colSpan={5} className="py-2 text-red-600">✗ {p.error}</td></tr>
                ) : (
                  <tr key={i} className="align-top" title={p.raw_text}>
                    <td className={`py-2 pr-3 font-medium tabular-nums ${p.direction === 'credit' ? 'text-emerald-600' : 'text-red-600'}`}>
                      {p.amount == null ? <span className="text-red-600">not found</span> : (p.direction === 'credit' ? '+' : '−') + money(p.amount)}
                    </td>
                    <td className="pr-3 whitespace-nowrap">{p.date || '–'} <span className="text-slate-400">{p.time?.slice(0, 5)}</span></td>
                    <td className="pr-3">{p.counterparty || '–'}</td>
                    <td className="pr-3">
                      {p.amount == null ? <span className="text-xs text-slate-500">Not a transaction – will be skipped</span> : <>
                        <CategoryBadge category={p.category} />
                        {p.category_confidence != null &&
                          <div className={`mt-1 text-xs ${p.category_confidence < 0.5 ? 'font-medium text-amber-600' : 'text-slate-400'}`}>
                            {(p.category_confidence * 100).toFixed(0)}% sure{p.category_confidence < 0.5 && ' – please check'} · <SourceChip source={p.category_source} />
                          </div>}
                      </>}
                    </td>
                    <td className="pr-3">
                      <div className="flex flex-wrap gap-1">
                        {Object.entries(p.sources).map(([f, s]) => <span key={f} className="text-xs text-slate-500">{f}:<SourceChip source={s} /></span>)}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      <ManualEntry />
    </div>
  )
}

function ManualEntry() {
  const [cats, setCats] = useState([])
  const [form, setForm] = useState({ amount: '', direction: 'debit', txn_date: new Date().toLocaleDateString('en-CA'), category: 'Food', note: '' })
  const [msg, setMsg] = useState(null)
  useEffect(() => { api.categories().then(setCats).catch(() => {}) }, [])
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  async function submit(e) {
    e.preventDefault(); setMsg(null)
    try {
      await api.addManual({ ...form, amount: Number(form.amount), note: form.note || null })
      setMsg('Saved.'); setForm({ ...form, amount: '', note: '' })
    } catch (err) { setMsg('Error: ' + err.message) }
  }

  return (
    <Card title="Or add a cash transaction by hand">
      <form onSubmit={submit} className="flex flex-wrap items-end gap-3">
        <input required type="number" min="1" step="any" placeholder="Amount" value={form.amount} onChange={set('amount')} className={`${inputClass} w-32`} />
        <select value={form.direction} onChange={set('direction')} className={inputClass}>
          <option value="debit">Spent</option><option value="credit">Received</option>
        </select>
        <input type="date" value={form.txn_date} onChange={set('txn_date')} className={inputClass} />
        <select value={form.category} onChange={set('category')} className={inputClass}>
          {cats.map((c) => <option key={c}>{c}</option>)}
        </select>
        <input placeholder="Note (optional)" value={form.note} onChange={set('note')} className={`${inputClass} flex-1`} />
        <Button type="submit">Add</Button>
        {msg && <span className="text-sm text-slate-600">{msg}</span>}
      </form>
    </Card>
  )
}
