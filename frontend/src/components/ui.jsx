// Small reusable building blocks so every page looks the same.
import { CATEGORY_COLORS } from '../api'

export function Card({ title, children, className = '' }) {
  return (
    <section className={`rounded-xl border border-slate-200 bg-white p-5 shadow-sm ${className}`}>
      {title && <h2 className="mb-4 text-sm font-semibold uppercase tracking-wide text-slate-500">{title}</h2>}
      {children}
    </section>
  )
}

export function Button({ variant = 'primary', className = '', ...props }) {
  const styles = {
    primary: 'bg-indigo-600 text-white hover:bg-indigo-700 disabled:bg-indigo-300',
    secondary: 'border border-slate-300 bg-white text-slate-700 hover:bg-slate-50 disabled:text-slate-300',
    danger: 'text-red-600 hover:bg-red-50',
  }
  return (
    <button
      className={`rounded-lg px-4 py-2 text-sm font-medium transition-colors disabled:cursor-not-allowed ${styles[variant]} ${className}`}
      {...props}
    />
  )
}

export function CategoryBadge({ category }) {
  const color = CATEGORY_COLORS[category] || '#78716c'
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium"
          style={{ backgroundColor: color + '1f', color }}>
      <span className="h-1.5 w-1.5 rounded-full" style={{ backgroundColor: color }} />
      {category}
    </span>
  )
}

export function SourceChip({ source }) {
  const styles = { regex: 'bg-sky-50 text-sky-700', ner: 'bg-violet-50 text-violet-700',
                   model: 'bg-emerald-50 text-emerald-700', rule: 'bg-amber-50 text-amber-700',
                   user: 'bg-slate-100 text-slate-700', category: 'bg-slate-100 text-slate-600' }
  return <span className={`rounded px-1.5 py-0.5 font-mono text-[11px] ${styles[source] || 'bg-slate-100'}`}>{source}</span>
}

export function ErrorBox({ error }) {
  if (!error) return null
  return (
    <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
      {String(error.message || error)}
      {String(error.message || error).includes('Failed to fetch') &&
        ' — is the backend running? (uvicorn app.main:app --reload --app-dir backend)'}
    </div>
  )
}

export const inputClass =
  'rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-100'
