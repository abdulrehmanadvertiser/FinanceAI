import { useEffect, useRef, useState } from 'react'
import { api } from '../api'
import { Button, inputClass } from '../components/ui'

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
  if (!r) return null
  const parts = [`${INTENT_NAMES[r.intent] || r.intent} · ${(r.confidence * 100).toFixed(0)}% sure`]
  if (r.period) parts.push(`${r.period.start} → ${r.period.end}`)
  if (r.category) parts.push(r.category)
  if (r.counterparty) parts.push(r.counterparty)
  if (r.data?.count !== undefined) parts.push(`calculated from ${r.data.count} saved transaction${r.data.count === 1 ? '' : 's'}`)
  return <div className="mt-2 text-[11px] text-slate-400">{parts.join(' · ')}</div>
}

function when(ts) {
  const d = new Date(ts.endsWith('Z') ? ts : ts + 'Z')        // the server stores UTC
  const today = new Date()
  return d.toDateString() === today.toDateString()
    ? d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    : d.toLocaleDateString([], { day: 'numeric', month: 'short' })
}

export default function Assistant({ onClose }) {
  const [chats, setChats] = useState([])
  const [activeId, setActiveId] = useState(null)      // null = a new, empty chat (saved on first question)
  const [messages, setMessages] = useState([])
  const [q, setQ] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  const end = useRef(null)

  const refreshList = () => api.chats().then(setChats).catch(setError)
  useEffect(() => { refreshList() }, [])
  useEffect(() => { end.current?.scrollIntoView({ behavior: 'smooth' }) }, [messages])

  function newChat() { setActiveId(null); setMessages([]); setError(null) }

  async function openChat(id) {
    setError(null)
    try { const c = await api.chat(id); setActiveId(id); setMessages(c.messages) } catch (e) { setError(e) }
  }

  async function ask(question) {
    if (!question.trim() || busy) return
    const pending = { id: 'pending', role: 'user', text: question }
    setMessages((m) => [...m, pending]); setQ(''); setBusy(true); setError(null)
    try {
      const r = await api.chatAsk(question, activeId)
      setActiveId(r.session.id)
      setMessages((m) => [...m.filter((x) => x.id !== 'pending'), r.question, r.answer])
      refreshList()
    } catch (e) {
      setMessages((m) => m.filter((x) => x.id !== 'pending'))
      setQ(question)                                   // nothing was saved; give the text back
      setError(e)
    } finally { setBusy(false) }
  }

  async function remove(c) {
    if (!window.confirm(`Delete the chat “${c.title}”? This cannot be undone.`)) return
    try {
      await api.chatDelete(c.id)
      if (c.id === activeId) newChat()
      refreshList()
    } catch (e) { setError(e) }
  }

  async function rename(c) {
    const title = window.prompt('New name for this chat:', c.title)
    if (!title || !title.trim()) return
    try { await api.chatRename(c.id, title.trim()); refreshList() } catch (e) { setError(e) }
  }

  return (
    <div className="flex h-full flex-col gap-4">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold">Assistant</h1>
          <p className="text-sm text-slate-500">
            Ask about your transactions in English or Roman Urdu. Every number is calculated from your saved records. Chats are saved automatically.
          </p>
        </div>
        {onClose && (
          <button onClick={onClose} title="Close (Esc)" aria-label="Close assistant"
            className="rounded-lg p-2 text-xl leading-none text-slate-400 hover:bg-slate-100 hover:text-slate-700">✕</button>
        )}
      </div>

      <div className="flex min-h-0 flex-1 flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm md:flex-row">
        {/* ---- sidebar: saved chats ---- */}
        <aside className="flex max-h-40 flex-col border-b border-slate-200 bg-slate-50 md:max-h-none md:w-64 md:border-b-0 md:border-r">
          <div className="p-3">
            <Button className="w-full" onClick={newChat}>+ New chat</Button>
          </div>
          <div className="flex-1 overflow-y-auto px-2 pb-3">
            {chats.length === 0 && <p className="px-2 text-xs text-slate-400">No saved chats yet.</p>}
            {chats.map((c) => (
              <div key={c.id}
                className={`group mb-1 flex cursor-pointer items-center gap-2 rounded-lg px-3 py-2 text-sm ${c.id === activeId
                  ? 'bg-indigo-100 text-indigo-800' : 'text-slate-700 hover:bg-slate-200/60'}`}
                onClick={() => openChat(c.id)}>
                <div className="min-w-0 flex-1">
                  <div className="truncate">{c.title}</div>
                  <div className="text-[11px] text-slate-400">{when(c.updated_at)} · {c.message_count / 2} question{c.message_count === 2 ? '' : 's'}</div>
                </div>
                <button title="Rename" onClick={(e) => { e.stopPropagation(); rename(c) }}
                  className="hidden text-xs text-slate-400 hover:text-slate-700 group-hover:block">✎</button>
                <button title="Delete" onClick={(e) => { e.stopPropagation(); remove(c) }}
                  className="hidden text-xs text-slate-400 hover:text-red-600 group-hover:block">✕</button>
              </div>
            ))}
          </div>
        </aside>

        {/* ---- conversation ---- */}
        <section className="flex min-h-0 flex-1 flex-col">
          <div className="flex-1 space-y-3 overflow-y-auto p-5">
            {messages.length === 0 && (
              <div className="pt-6 text-center text-sm text-slate-500">
                <p className="mb-3">New chat – try one of these:</p>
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
            {messages.map((m) => (
              <div key={m.id} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                <div className={`max-w-[85%] rounded-2xl px-4 py-2.5 text-sm ${m.role === 'user'
                  ? 'bg-indigo-600 text-white' : 'border border-slate-200 bg-slate-50 text-slate-800'}`}>
                  <div className="whitespace-pre-line">{m.text.replaceAll('; ', '\n')}</div>
                  {m.role === 'assistant' && <Meta r={m.meta} />}
                </div>
              </div>
            ))}
            {busy && <div className="text-sm text-slate-400">Thinking…</div>}
            {error && <div className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">{String(error.message || error)}</div>}
            <div ref={end} />
          </div>
          <form onSubmit={(e) => { e.preventDefault(); ask(q) }} className="flex gap-2 border-t border-slate-200 p-3">
            <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="e.g. khane par is mahine kitna kharch hua?"
              className={`${inputClass} flex-1`} />
            <Button type="submit" disabled={busy || !q.trim()}>Ask</Button>
          </form>
        </section>
      </div>
    </div>
  )
}
