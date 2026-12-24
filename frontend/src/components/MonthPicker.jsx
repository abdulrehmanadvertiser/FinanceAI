import { useRef } from 'react'
import { monthName, shiftMonth, thisMonth } from '../api'
import { Icon } from './ui'

// Arrows move one month; the name in the middle opens the browser's month list.
export default function MonthPicker({ month, setMonth }) {
  const input = useRef(null)
  const latest = thisMonth()
  const arrow = 'flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-panel hover:bg-line disabled:bg-transparent disabled:text-muted/50'

  function openList() {
    try { input.current.showPicker() } catch { input.current.focus() }     // older browsers have no showPicker
  }

  return (
    <div className="flex items-center rounded-full bg-white p-1">
      <button className={arrow} onClick={() => setMonth(shiftMonth(month, -1))} aria-label="Previous month">
        <Icon name="left" className="h-4 w-4" />
      </button>
      <div className="relative">
        <button onClick={openList} aria-label={`Choose month, now ${monthName(month)}`}
          className="h-11 whitespace-nowrap rounded-full px-2 text-sm font-medium hover:bg-panel md:min-w-36 md:text-[15px]">
          <span className="md:hidden">{monthName(month, 'short')}</span>
          <span className="hidden md:inline">{monthName(month)}</span>
        </button>
        <input ref={input} type="month" value={month} max={latest} tabIndex={-1} aria-hidden="true"
          onChange={(e) => e.target.value && e.target.value <= latest && setMonth(e.target.value)}
          className="pointer-events-none absolute inset-0 h-full w-full opacity-0" />
      </div>
      <button className={arrow} onClick={() => setMonth(shiftMonth(month, 1))} disabled={month >= latest} aria-label="Next month">
        <Icon name="right" className="h-4 w-4" />
      </button>
    </div>
  )
}
