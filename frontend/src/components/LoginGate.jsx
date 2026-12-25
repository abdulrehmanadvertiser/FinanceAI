// Online, the app opens only after a login. Each person types their email, gets a 6-digit code,
// and types it here. On the laptop the server says that no login is needed.
import { useCallback, useEffect, useState } from 'react'
import { api, LOGGED_OUT } from '../api'
import Logo from './Logo'
import { Button, Card, ErrorBox, inputClass } from './ui'

const RETRY_MS = 4000
const wait = (ms) => new Promise((done) => setTimeout(done, ms))

export default function LoginGate({ children }) {
  const [state, setState] = useState('checking')     // checking | waking | offline | login | open

  // The free online server sleeps when nobody uses it and needs about a minute to wake up.
  const check = useCallback(async () => {
    setState('checking')
    const slow = setTimeout(() => setState('waking'), 2500)
    try {
      for (let attempt = 0; attempt < 30; attempt++) {
        try {
          const s = await api.session()
          setState(s.logged_in ? 'open' : 'login')
          return
        } catch {
          if (!navigator.onLine) break
          await wait(RETRY_MS)
        }
      }
      setState('offline')
    } finally { clearTimeout(slow) }
  }, [])

  useEffect(() => { check() }, [check])
  useEffect(() => {
    const onLoggedOut = () => setState('login')
    window.addEventListener(LOGGED_OUT, onLoggedOut)
    return () => window.removeEventListener(LOGGED_OUT, onLoggedOut)
  }, [])

  if (state === 'open') return children
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-5 px-4 pb-24">
      <Logo />
      {state === 'waking' && (
        <p role="status" className="max-w-xs text-center text-[15px] text-muted">
          Waking up the server. This can take about a minute when the app has not been used for a while.
        </p>
      )}
      {state === 'offline' && (
        <div className="space-y-4 text-center">
          <p className="text-[15px] text-muted">The server cannot be reached. Check your internet connection.</p>
          <Button onClick={check}>Try again</Button>
        </div>
      )}
      {state === 'login' && <EmailLogin onDone={() => setState('open')} />}
    </div>
  )
}

function EmailLogin({ onDone }) {
  const [step, setStep] = useState('email')          // email | code
  const [email, setEmail] = useState('')
  const [code, setCode] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  const [info, setInfo] = useState(null)

  async function sendCode(e) {
    e?.preventDefault()
    setBusy(true); setError(null); setInfo(null)
    try {
      await api.requestCode(email.trim())
      setStep('code')
      setInfo(`We sent a 6-digit code to ${email.trim()}. It is valid for 10 minutes.`)
    } catch (err) { setError(err) } finally { setBusy(false) }
  }

  async function checkCode(e) {
    e.preventDefault()
    setBusy(true); setError(null)
    try { await api.verifyCode(email.trim(), code.trim()); onDone() }
    catch (err) { setError(err) } finally { setBusy(false) }
  }

  return (
    <Card className="w-full max-w-sm">
      {step === 'email' ? (
        <form onSubmit={sendCode} className="space-y-4">
          <label className="block space-y-1.5">
            <span className="text-[15px] font-medium">Email</span>
            <input type="email" autoComplete="email" required autoFocus value={email}
              onChange={(e) => setEmail(e.target.value)} className={`${inputClass} w-full text-base`} />
          </label>
          <ErrorBox error={error} />
          <Button type="submit" disabled={busy || !email.trim()} className="w-full">
            {busy ? 'Sending…' : 'Send me a code'}
          </Button>
        </form>
      ) : (
        <form onSubmit={checkCode} className="space-y-4">
          {info && <p className="text-[15px] text-muted">{info}</p>}
          <label className="block space-y-1.5">
            <span className="text-[15px] font-medium">6-digit code</span>
            <input inputMode="numeric" autoComplete="one-time-code" required autoFocus maxLength={6} pattern="\d{6}"
              value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, ''))}
              className={`${inputClass} w-full text-center text-xl tracking-[0.4em]`} />
          </label>
          <ErrorBox error={error} />
          <Button type="submit" disabled={busy || code.length !== 6} className="w-full">
            {busy ? 'Checking…' : 'Log in'}
          </Button>
          <div className="flex justify-between text-sm">
            <button type="button" className="text-muted underline-offset-4 hover:underline"
              onClick={() => { setStep('email'); setCode(''); setError(null) }}>Change email</button>
            <button type="button" className="text-muted underline-offset-4 hover:underline" disabled={busy}
              onClick={sendCode}>Send a new code</button>
          </div>
        </form>
      )}
    </Card>
  )
}
