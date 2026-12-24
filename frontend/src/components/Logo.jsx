// a payment card: chip, contactless mark and card number
export default function Logo() {
  return (
    <div className="flex shrink-0 items-center gap-2.5 rounded-[18px] bg-white py-1.5 pl-1.5 pr-3 md:gap-3 md:pr-5">
      <svg viewBox="0 0 40 40" className="h-10 w-10 shrink-0" aria-hidden="true">
        <rect width="40" height="40" rx="10" fill="#F0562D" />
        <rect x="6" y="10" width="28" height="20" rx="3.5" fill="#fff" />
        <rect x="9.5" y="14" width="6" height="4.5" rx="1" fill="#F7A98F" />
        <line x1="12.5" y1="14" x2="12.5" y2="18.5" stroke="#F0562D" strokeWidth="0.8" />
        <path d="M26 13.5a5 5 0 010 6M28.5 12a8 8 0 010 9" stroke="#F0562D" strokeWidth="1.6" fill="none" strokeLinecap="round" />
        <g fill="#F0562D">
          <circle cx="11" cy="24.5" r="1.2" /><circle cx="14.5" cy="24.5" r="1.2" />
          <circle cx="18" cy="24.5" r="1.2" /><circle cx="21.5" cy="24.5" r="1.2" />
        </g>
        <rect x="25" y="23.5" width="6" height="2" rx="1" fill="#FBD3C6" />
      </svg>
      <span className="text-lg font-semibold tracking-tight">Finance<span className="text-brand-deep">AI</span></span>
    </div>
  )
}
