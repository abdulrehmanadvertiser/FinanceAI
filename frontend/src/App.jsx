import { useEffect, useState } from 'react'
import { api } from './api'
import ErrorBoundary from './components/ErrorBoundary'
import Logo from './components/Logo'
import DateRangePicker from './components/DateRangePicker'
import { Icon } from './components/ui'
import Dashboard from './pages/Dashboard'
import AddMessages from './pages/AddMessages'
import Transactions from './pages/Transactions'
import Settings from './pages/Settings'
import Assistant from './pages/Assistant'
import { presetRange, rememberRange } from './dateRange'

const PAGES = [
  { id: 'dashboard', label: 'Dashboard', component: Dashboard },
  { id: 'add', label: 'Add SMS', component: AddMessages },
  { id: 'transactions', label: 'Transactions', component: Transactions },
  { id: 'settings', label: 'Settings', component: Settings },
]

export default function App() {
  const [page, setPage] = useState('dashboard')
  const [range, setRange] = useState(() => presetRange('last30'))   // the period shown on the dashboard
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
    <div className="min-h-screen">
      <header className="z-50 bg-canvas/95 backdrop-blur md:sticky md:top-0">
        <div className="mx-auto flex max-w-[1488px] flex-wrap items-center justify-between gap-x-2 gap-y-2.5 px-3.5 py-3.5 md:gap-4 md:px-6 md:py-4">
          <Logo />
          <nav aria-label="Main" className="no-scrollbar order-3 flex w-full justify-between overflow-x-auto rounded-full bg-white p-1 min-[62rem]:order-none min-[62rem]:w-auto">
            {PAGES.map((p) => (
              <button key={p.id} onClick={() => setPage(p.id)} aria-current={page === p.id ? 'page' : undefined}
                className={`h-11 flex-auto whitespace-nowrap rounded-full px-2.5 text-sm font-medium transition-colors md:px-5 md:text-[15px] ${page === p.id
                  ? 'bg-ink text-white' : 'text-muted hover:text-ink'}`}>
                {p.label}
              </button>
            ))}
          </nav>
          {page === 'dashboard'
            ? <DateRangePicker range={range} onChange={(r) => { rememberRange(r); setRange(r) }} />
            : <div className="hidden w-60 min-[62rem]:block" />}
        </div>
      </header>
      {backendOk === false && (
        <div className="bg-danger px-6 py-2 text-center text-sm text-white">
          Backend is not reachable. Start it with: uvicorn app.main:app --reload --app-dir backend
        </div>
      )}
      <main className="mx-auto max-w-[1488px] px-3.5 pb-24 pt-1 md:px-6">
        <ErrorBoundary resetKey={page}>
          <Current goTo={setPage} range={range} />
        </ErrorBoundary>
      </main>

      {/* Assistant: a button on every page instead of a separate tab */}
      {!assistantOpen && (
        <button onClick={() => setAssistantOpen(true)} aria-label="Open assistant"
          className="fixed bottom-6 right-6 z-40 flex items-center gap-2 rounded-full bg-ink px-6 py-3.5 text-[15px] font-medium text-white shadow-lg shadow-black/20 hover:bg-black">
          <Icon name="pencil" />
          Assistant
        </button>
      )}

      {/* kept mounted while closed, so the open chat is still there next time */}
      <div className={assistantOpen ? 'fixed inset-0 z-50 flex justify-end' : 'hidden'} role="dialog" aria-modal="true" aria-label="Assistant">
        <div className="absolute inset-0 bg-ink/40" onClick={() => setAssistantOpen(false)} />
        <div className="relative h-full w-full max-w-5xl bg-canvas p-4 shadow-2xl sm:p-6">
          <ErrorBoundary resetKey="assistant">
            <Assistant onClose={() => setAssistantOpen(false)} />
          </ErrorBoundary>
        </div>
      </div>
    </div>
  )
}
