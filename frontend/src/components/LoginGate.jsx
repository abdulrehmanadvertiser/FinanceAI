// Online, the app opens only after the password. On the laptop the server says
// that no login is needed, and this component shows the app straight away.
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
      {state === 'login' && <LoginForm onDone={() => setState('open')} />}
    </div>
  )
}

function LoginForm({ onDone }) {
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)

  async function submit(e) {
    e.preventDefault()
    setBusy(true); setError(null)
    try { await api.login(password); onDone() }
    catch (err) { setError(err) } finally { setBusy(false) }
  }

  return (
    <Card className="w-full max-w-sm">
      <form onSubmit={submit} className="space-y-4">
        <label className="block space-y-1.5">
          <span className="text-[15px] font-medium">Password</span>
          <input type="password" autoComplete="current-password" required autoFocus value={password}
            onChange={(e) => setPassword(e.target.value)} className={`${inputClass} w-full text-base`} />
        </label>
        <ErrorBox error={error} />
        <Button type="submit" disabled={busy} className="w-full">{busy ? 'Checking…' : 'Log in'}</Button>
      </form>
    </Card>
  )
}
