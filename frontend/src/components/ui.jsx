// Small reusable building blocks so every page looks the same.
import { CATEGORY_COLORS } from '../api'

export function Card({ title, action, children, className = '' }) {
  return (
    <section className={`min-w-0 rounded-3xl bg-white p-4 sm:p-6 ${className}`}>
      {(title || action) && (
        <div className="mb-4 flex items-start justify-between gap-3">
          <h2 className="text-lg font-semibold tracking-tight">{title}</h2>
          {action}
        </div>
      )}
      {children}
    </section>
  )
}

export function PageTitle({ title, children }) {
  return (
    <div>
      <h1 className="text-[28px] font-semibold leading-tight tracking-tight md:text-[34px]">{title}</h1>
      {children && <p className="mt-1 max-w-3xl text-[15px] text-muted">{children}</p>}
    </div>
  )
}

const ICONS = {
  sms: 'M20 4H4v13h4v3.5L12 17h8zM12 7.5v6M9 10.5h6',
  list: 'M9 6h11M9 12h11M9 18h11M4.5 6h.01M4.5 12h.01M4.5 18h.01',
  out: 'M7 17L17 7M9 7h8v8',
  in: 'M17 7L7 17M15 17H7V9',
  swap: 'M4 9h15l-3.5-3.5M20 15H5l3.5 3.5',
  left: 'M15 18l-6-6 6-6',
  right: 'M9 18l6-6-6-6',
  pencil: 'M12 20h9M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z',
  calendar: 'M7 3v3M17 3v3M4 9h16M5 5h14v15H5zM9 13h.01M12 13h.01M15 13h.01M9 16.5h.01M12 16.5h.01',
  down: 'M6 9l6 6 6-6',
}

export function Icon({ name, className = 'h-5 w-5' }) {
  return (
    <svg viewBox="0 0 24 24" className={`shrink-0 ${className}`} fill="none" stroke="currentColor"
      strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={ICONS[name]} />
    </svg>
  )
}

export function Button({ variant = 'primary', className = '', ...props }) {
  const styles = {
    primary: 'bg-ink text-white hover:bg-black disabled:bg-line disabled:text-muted',
    secondary: 'bg-panel text-ink hover:bg-line disabled:text-muted',
    danger: 'text-danger hover:bg-red-50',
  }
  return (
    <button
      className={`inline-flex min-h-11 items-center justify-center gap-2 rounded-full px-5 py-2 text-[15px] font-medium transition-colors disabled:cursor-not-allowed ${styles[variant]} ${className}`}
      {...props}
    />
  )
}

export function CategoryBadge({ category }) {
  return (
    <span className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-full bg-panel px-2.5 py-1 text-xs font-medium">
      <span className="h-2 w-2 rounded-full" style={{ backgroundColor: CATEGORY_COLORS[category] || CATEGORY_COLORS.Other }} />
      {category}
    </span>
  )
}

export function SourceChip({ source }) {
  const styles = { ner: 'bg-blush text-ink', model: 'bg-emerald-50 text-positive', rule: 'bg-amber-50 text-amber-800' }
  return <span className={`rounded-md px-1.5 py-0.5 font-mono text-[11px] ${styles[source] || 'bg-panel text-muted'}`}>{source}</span>
}

export function ErrorBox({ error }) {
  if (!error) return null
  return (
    <div role="alert" className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-danger">
      {String(error.message || error)}
      {String(error.message || error).includes('Failed to fetch') &&
        '. Is the backend running? (uvicorn app.main:app --reload --app-dir backend)'}
    </div>
  )
}

export const inputClass =
  'min-h-11 rounded-2xl border border-line bg-white px-3.5 py-2 text-[15px] focus:border-ink focus:outline-none focus:ring-2 focus:ring-blush'
