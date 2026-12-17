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
  { id: 'assistant', label: 'Assistant', component: Assistant },
  { id: 'add', label: 'Add SMS', component: AddMessages },
  { id: 'transactions', label: 'Transactions', component: Transactions },
  { id: 'settings', label: 'Settings', component: Settings },
]

export default function App() {
  const [page, setPage] = useState('dashboard')
  const [backendOk, setBackendOk] = useState(null)

  useEffect(() => {
    api.health().then(() => setBackendOk(true)).catch(() => setBackendOk(false))
  }, [])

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
      <main className="mx-auto max-w-6xl px-6 py-8">
        <ErrorBoundary resetKey={page}>
          <Current goTo={setPage} />
        </ErrorBoundary>
      </main>
    </div>
  )
}
