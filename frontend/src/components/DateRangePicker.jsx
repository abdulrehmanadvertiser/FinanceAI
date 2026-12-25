// The date selector in the header, in the style of Meta Ads Manager:
// quick presets on the left (Recently used, then the list), a calendar on the right.
// Presets apply at once. A custom range: tap the first day, tap the last day, then Apply.
import { useEffect, useRef, useState } from 'react'
import {
  addDays, customRange, isoOf, PRESETS, presetRange, rangeLabel, recentRanges, rememberRange, todayIso,
} from '../dateRange'
import { Icon } from './ui'

const WEEK = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']

export default function DateRangePicker({ range, onChange }) {
  const [open, setOpen] = useState(false)
  const [draft, setDraft] = useState(range)            // the range shown in the panel, before Apply
  const [first, setFirst] = useState(null)             // first tapped day of a custom range
  const [view, setView] = useState(todayIso().slice(0, 7))   // the month on the calendar: "2026-12"
  const wrap = useRef(null)

  useEffect(() => {
    if (!open) return
    const onDown = (e) => { if (!wrap.current?.contains(e.target)) setOpen(false) }
    const onKey = (e) => { if (e.key === 'Escape') setOpen(false) }
    document.addEventListener('mousedown', onDown)
    document.addEventListener('keydown', onKey)
    return () => { document.removeEventListener('mousedown', onDown); document.removeEventListener('keydown', onKey) }
  }, [open])

  function openPanel() {
    setDraft(range)
    setFirst(null)
    setView((range.end || todayIso()).slice(0, 7))
    setOpen(true)
  }

  function choose(r) {
    rememberRange(r)
    onChange(r)
    setOpen(false)
  }

  function choosePreset(id) { choose(presetRange(id)) }

  function chooseRecent(r) {
    const isPreset = PRESETS.some((p) => p.id === r.preset)
    choose(isPreset ? presetRange(r.preset) : r)
  }

  function tapDay(iso) {
    if (!first) { setFirst(iso); setDraft(customRange(iso, iso)); return }
    const [a, b] = iso < first ? [iso, first] : [first, iso]
    setFirst(null)
    setDraft(customRange(a, b))
  }

  const today = todayIso()
  const [y, m] = view.split('-').map(Number)
  const lead = new Date(y, m - 1, 1).getDay()
  const count = new Date(y, m, 0).getDate()
  const cells = [...Array(lead).fill(null), ...Array.from({ length: count }, (_, i) => isoOf(new Date(y, m - 1, i + 1)))]
  const canNext = view < today.slice(0, 7)
  const monthTitle = new Date(y, m - 1, 1).toLocaleDateString('en-GB', { month: 'long', year: 'numeric' })
  const recent = recentRanges().slice(0, 2)
  const draftOk = !!draft.start && !!draft.end && !first

  return (
    <div ref={wrap} className="relative">
      <button onClick={() => (open ? setOpen(false) : openPanel())} aria-haspopup="dialog" aria-expanded={open}
        className="flex h-11 items-center gap-2 whitespace-nowrap rounded-full bg-white px-4 text-sm font-medium hover:bg-panel md:text-[15px]">
        <Icon name="calendar" className="h-4 w-4" />
        <span>{rangeLabel(range)}</span>
        <Icon name="down" className="h-4 w-4 text-muted" />
      </button>

      {open && (
        <div role="dialog" aria-label="Choose dates"
          className="absolute right-0 top-full z-50 mt-2 flex w-[min(94vw,600px)] flex-col rounded-3xl bg-white p-3 shadow-2xl shadow-black/15 md:flex-row md:p-0">
          <div className="border-b border-line p-2 md:w-52 md:shrink-0 md:border-b-0 md:border-r md:py-4">
            {recent.length > 0 && (
              <>
                <p className="px-3 pb-1 pt-1 text-xs font-medium uppercase tracking-wide text-muted">Recently used</p>
                {recent.map((r) => <PresetRow key={`recent-${r.preset}-${r.start}`} checked={r.preset === range.preset && r.start === range.start}
                  label={rangeLabel(r)} onClick={() => chooseRecent(r)} />)}
                <div className="my-2 border-t border-line" />
              </>
            )}
            {PRESETS.map((p) => <PresetRow key={p.id} checked={range.preset === p.id} label={p.label}
              onClick={() => choosePreset(p.id)} />)}
          </div>

          <div className="flex min-w-0 flex-1 flex-col p-3 md:p-4">
            <div className="mb-2 flex items-center justify-between">
              <button onClick={() => setView(addDays(`${view}-01`, -1).slice(0, 7))} aria-label="Previous month"
                className="flex h-9 w-9 items-center justify-center rounded-full hover:bg-panel">
                <Icon name="left" className="h-4 w-4" />
              </button>
              <span className="font-medium">{monthTitle}</span>
              <button onClick={() => canNext && setView(addDays(`${view}-28`, 7).slice(0, 7))} disabled={!canNext}
                aria-label="Next month" className="flex h-9 w-9 items-center justify-center rounded-full hover:bg-panel disabled:text-muted/40">
                <Icon name="right" className="h-4 w-4" />
              </button>
            </div>
            <div className="grid grid-cols-7 text-center text-xs text-muted">
              {WEEK.map((d) => <span key={d} className="py-1">{d}</span>)}
            </div>
            <div className="grid grid-cols-7 gap-y-1 text-center text-sm">
              {cells.map((iso, i) => iso ? <Day key={iso} iso={iso} draft={draft} first={first} today={today} onTap={tapDay} /> : <span key={`e${i}`} />)}
            </div>
            <div className="mt-auto flex items-center justify-between gap-2 pt-4">
              <span className="text-[13px] text-muted">
                {first ? 'Now tap the last day' : draftOk ? `${rangeLabel(draft)}` : 'Tap a day to start'}
              </span>
              <div className="flex gap-2">
                <button onClick={() => setOpen(false)} className="h-10 rounded-full px-4 text-sm font-medium text-muted hover:bg-panel">Cancel</button>
                <button onClick={() => choose(draft)} disabled={!draftOk}
                  className="h-10 rounded-full bg-ink px-5 text-sm font-medium text-white disabled:bg-line disabled:text-muted">Apply</button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

function PresetRow({ checked, label, onClick }) {
  return (
    <button onClick={onClick} role="radio" aria-checked={checked}
      className="flex w-full items-center gap-3 rounded-xl px-3 py-2 text-left text-sm hover:bg-panel">
      <span className={`flex h-4 w-4 shrink-0 items-center justify-center rounded-full border ${checked ? 'border-ink' : 'border-line'}`}>
        {checked && <span className="h-2 w-2 rounded-full bg-ink" />}
      </span>
      {label}
    </button>
  )
}

function Day({ iso, draft, first, today, onTap }) {
  const disabled = iso > today
  const day = Number(iso.slice(8))
  const isEdge = iso === draft.start || iso === draft.end || iso === first
  const inside = !!draft.start && !!draft.end && iso > draft.start && iso < draft.end
  return (
    <button onClick={() => onTap(iso)} disabled={disabled} aria-label={iso}
      aria-pressed={isEdge}
      className={`mx-auto flex h-9 w-9 items-center justify-center rounded-full text-sm
        ${isEdge ? 'bg-ink font-semibold text-white' : inside ? 'bg-panel' : ''}
        ${disabled ? 'text-muted/40' : 'hover:bg-line'}`}>
      {day}
    </button>
  )
}
