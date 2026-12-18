import { useEffect, useState } from 'react'
import { api } from './api'
import ErrorBoundary from './components/ErrorBoundary'
import Dashboard from './pages/Dashboard'
import AddMessages from './pages/AddMessages'
import Transactions from './pages/Transactions'
import Settings from './pages/Settings'
import Assistant from './pages/Assistant'

const PAGES = [
  { id: 'dashboard', label: 'Dashboard', component: Dashboard },
  { id: 'add', label: 'Add SMS', component: AddMessages },
  { id: 'transactions', label: 'Transactions', component: Transactions },
  { id: 'settings', label: 'Settings', component: Settings },
]

export default function App() {
  const [page, setPage] = useState('dashboard')
  const [backendOk, setBackendOk] = useState(null)
  const [assistantOpen, setAssistantOpen] = useState(false)

  useEffect(() => {
    api.health().then(() => setBackendOk(true)).catch(() => setBackendOk(false))
  }, [])

  // Esc closes the assistant; the page behind it does not scroll while it is open
  useEffect(() => {
    if (!assistantOpen) return
    const onKey = (e) => { if (e.key === 'Escape') setAssistantOpen(false) }
    window.addEventListener('keydown', onKey)
    document.body.style.overflow = 'hidden'
    return () => { window.removeEventListener('keydown', onKey); document.body.style.overflow = '' }
  }, [assistantOpen])

  const Current = PAGES.find((p) => p.id === page).component
  return (
    <div className="min-h-screen text-slate-800">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-3">
          <div className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-600 text-sm font-bold text-white">F</div>
            <span className="font-semibold">FinanceAI</span>
            <span className="hidden text-xs text-slate-400 sm:inline">· NLP expense intelligence</span>
          </div>
          <nav className="flex gap-1">
            {PAGES.map((p) => (
              <button key={p.id} onClick={() => setPage(p.id)}
                className={`rounded-lg px-3 py-1.5 text-sm font-medium ${page === p.id
                  ? 'bg-indigo-50 text-indigo-700' : 'text-slate-600 hover:bg-slate-100'}`}>
                {p.label}
              </button>
            ))}
          </nav>
        </div>
      </header>
      {backendOk === false && (
        <div className="bg-red-600 px-6 py-2 text-center text-sm text-white">
          Backend is not reachable. Start it with: uvicorn app.main:app --reload --app-dir backend
        </div>
      )}
      <main className="mx-auto max-w-6xl px-6 pt-8 pb-24">
        <ErrorBoundary resetKey={page}>
          <Current goTo={setPage} />
        </ErrorBoundary>
      </main>

      {/* Assistant: a button on every page instead of a separate tab */}
      {!assistantOpen && (
        <button onClick={() => setAssistantOpen(true)} aria-label="Open assistant"
          className="fixed bottom-6 right-6 z-40 flex items-center gap-2 rounded-full bg-indigo-600 px-5 py-3 text-sm font-semibold text-white shadow-lg shadow-indigo-600/30 hover:bg-indigo-700 focus:outline-none focus:ring-4 focus:ring-indigo-300">
          <PencilIcon />
          Assistant
        </button>
      )}

      {/* kept mounted while closed, so the open chat is still there next time */}
      <div className={assistantOpen ? 'fixed inset-0 z-50 flex justify-end' : 'hidden'} role="dialog" aria-modal="true" aria-label="Assistant">
        <div className="absolute inset-0 bg-slate-900/30" onClick={() => setAssistantOpen(false)} />
        <div className="relative h-full w-full max-w-5xl bg-slate-50 p-4 shadow-2xl sm:p-6">
          <ErrorBoundary resetKey="assistant">
            <Assistant onClose={() => setAssistantOpen(false)} />
          </ErrorBoundary>
        </div>
      </div>
    </div>
  )
}

function PencilIcon() {
  return (
    <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2"
      strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M12 20h9" />
      <path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z" />
    </svg>
  )
}
