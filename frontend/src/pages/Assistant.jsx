import { useEffect, useRef, useState } from 'react'
import { api } from '../api'
import { Button, Card, inputClass } from '../components/ui'

const EXAMPLES = [
  'Is mahine kitna kharch hua?',
  'How much did I spend on food this month?',
  'Pichle mahine kitne paise aaye?',
  'Where did my money go?',
  'Sab se zyada paise kis ko diye?',
  'Show my last 5 transactions',
  'Compare this month with last month',
  'Mera balance kitna hai?',
  'Sab se bari payment kaun si thi?',
  'Aj kitna kharch hua?',
]

const INTENT_NAMES = {
  spending_total: 'spending total', income_total: 'income total', category_breakdown: 'category breakdown',
  top_payees: 'top payees', recent_transactions: 'recent transactions', compare_months: 'month comparison',
  last_balance: 'balance', extreme_transaction: 'largest / smallest', help: 'help', out_of_scope: 'out of scope',
}

function Meta({ r }) {
  const parts = [`${INTENT_NAMES[r.intent] || r.intent} · ${(r.confidence * 100).toFixed(0)}% sure`]
  if (r.period) parts.push(`${r.period.start} → ${r.period.end}`)
  if (r.category) parts.push(r.category)
  if (r.counterparty) parts.push(r.counterparty)
  if (r.data?.count !== undefined) parts.push(`calculated from ${r.data.count} saved transaction${r.data.count === 1 ? '' : 's'}`)
  return <div className="mt-2 text-[11px] text-slate-400">{parts.join(' · ')}</div>
}

export default function Assistant() {
  const [messages, setMessages] = useState([])
  const [q, setQ] = useState('')
  const [busy, setBusy] = useState(false)
  const end = useRef(null)
  // Braces matter: an effect may only return a cleanup function. New Chrome versions make
  // scrollIntoView() return a Promise, and returning that crashed the page.
  useEffect(() => { end.current?.scrollIntoView({ behavior: 'smooth' }) }, [messages])

  async function ask(question) {
    if (!question.trim() || busy) return
    setMessages((m) => [...m, { role: 'user', text: question }])
    setQ(''); setBusy(true)
    try {
      const r = await api.ask(question)
      setMessages((m) => [...m, { role: 'bot', text: r.answer, r }])
    } catch (e) {
      setMessages((m) => [...m, { role: 'bot', text: 'Error: ' + e.message }])
    } finally { setBusy(false) }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Assistant</h1>
        <p className="text-sm text-slate-500">
          Ask about your transactions in English or Roman Urdu. Every number is calculated from your saved records – nothing is guessed.
        </p>
      </div>

      <Card className="flex h-[32rem] flex-col p-0">
        <div className="flex-1 space-y-3 overflow-y-auto p-5">
          {messages.length === 0 && (
            <div className="text-center text-sm text-slate-500">
              <p className="mb-3">Try one of these:</p>
              <div className="flex flex-wrap justify-center gap-2">
                {EXAMPLES.map((e) => (
                  <button key={e} onClick={() => ask(e)}
                    className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs text-slate-700 hover:border-indigo-300 hover:bg-indigo-50">
                    {e}
                  </button>
                ))}
              </div>
            </div>
          )}
          {messages.map((m, i) => (
            <div key={i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`max-w-[80%] rounded-2xl px-4 py-2.5 text-sm ${m.role === 'user'
                ? 'bg-indigo-600 text-white' : 'border border-slate-200 bg-slate-50 text-slate-800'}`}>
                <div className="whitespace-pre-line">{m.text.replaceAll('; ', '\n')}</div>
                {m.r && <Meta r={m.r} />}
              </div>
            </div>
          ))}
          {busy && <div className="text-sm text-slate-400">Thinking…</div>}
          <div ref={end} />
        </div>
        <form onSubmit={(e) => { e.preventDefault(); ask(q) }} className="flex gap-2 border-t border-slate-200 p-3">
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="e.g. khane par is mahine kitna kharch hua?"
            className={`${inputClass} flex-1`} />
          <Button type="submit" disabled={busy || !q.trim()}>Ask</Button>
        </form>
      </Card>
    </div>
  )
}
