import { useEffect, useState } from 'react'
import { api, LOGGED_OUT } from '../api'
import { Button, Card, ErrorBox, inputClass, PageTitle } from '../components/ui'

function DatabaseCard() {
  const [info, setInfo] = useState(null)
  const [msg, setMsg] = useState(null)
  const load = () => api.dbInfo().then(setInfo).catch((e) => setMsg('Error: ' + e.message))
  useEffect(() => { load() }, [])

  async function backup() {
    setMsg(null)
    try { await api.backupNow(); setMsg('Backup saved.'); load() } catch (e) { setMsg('Error: ' + e.message) }
  }

  if (!info) return null
  if (info.online) return <OnlineDataCard />
  return (
    <Card title="Your data">
      <dl className="space-y-2 text-sm">
        <div><dt className="text-muted">Database file</dt><dd className="break-all font-mono text-xs">{info.database_file} ({info.size_kb} KB)</dd></div>
        <div><dt className="text-muted">Health check</dt>
          <dd className={info.integrity_ok ? 'text-positive' : 'font-semibold text-danger'}>
            {info.integrity_ok ? '✓ Database is healthy' : '✗ Problem found – restore the newest backup'}</dd></div>
        <div><dt className="text-muted">Backups ({info.backups.length}, newest first, kept: 14)</dt>
          <dd className="break-all font-mono text-xs">{info.backup_folder}</dd>
          <dd className="mt-1 text-xs text-muted">{info.backups.slice(0, 3).map((b) => b.file).join(', ') || 'none yet'}</dd></div>
      </dl>
      <p className="mt-3 text-xs text-muted">
        A backup is made automatically when the server starts (at most once an hour). The backup folder is inside
        your project, so OneDrive also keeps a cloud copy.
      </p>
      <div className="mt-3 flex items-center gap-3"><Button variant="secondary" onClick={backup}>Backup now</Button>{msg && <span className="text-sm">{msg}</span>}</div>
    </Card>
  )
}

function OnlineDataCard() {
  const [error, setError] = useState(null)
  async function logout() {
    try { await api.logout(); window.dispatchEvent(new Event(LOGGED_OUT)) } catch (e) { setError(e) }
  }
  return (
    <Card title="Your data">
      <p className="text-sm text-muted">
        Your data is stored in your online database, so your phone and laptop show the same transactions.
        Download a copy now and then and keep it somewhere safe.
      </p>
      <div className="mt-4 flex flex-wrap items-center gap-3">
        <a href="/api/system/export" download
          className="inline-flex min-h-11 items-center rounded-full bg-panel px-5 py-2 text-[15px] font-medium hover:bg-line">
          Download my data
        </a>
        <Button variant="danger" onClick={logout}>Log out</Button>
      </div>
      <ErrorBox error={error} />
    </Card>
  )
}

export default function Settings() {
  const [name, setName] = useState('')
  const [msg, setMsg] = useState(null)
  useEffect(() => { api.me().then((u) => setName(u.name)).catch(() => {}) }, [])

  const oneWord = name.split(',').map((n) => n.trim()).filter((n) => n && n.split(/\s+/).length < 2)

  async function save(e) {
    e.preventDefault()
    try { await api.setMe(name); setMsg('Saved.') } catch (err) { setMsg('Error: ' + err.message) }
  }

  return (
    <div className="max-w-xl space-y-6">
      <PageTitle title="Settings" />
      <Card title="Your name as banks write it">
        <form onSubmit={save} className="space-y-3">
          <input value={name} onChange={(e) => setName(e.target.value)} className={`${inputClass} w-full`}
            placeholder="ABDUR REHMAN, ABDUL REHMAN" />
          <p className="text-sm text-muted">
            Used to recognise money you move between <b>your own</b> accounts (Self Transfer), so it is not counted
            as spending. Banks spell names differently – write every spelling, separated by commas.
            Applies to SMS added from now on.
          </p>
          {oneWord.length > 0 && (
            <p className="rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-800">
              “{oneWord.join('”, “')}” is only one word and will be ignored – it would also match other people
              (e.g. “ABDUL” is in “ABDUL HAMEED”). Write the full name as it appears in your SMS.
            </p>
          )}
          <div className="flex items-center gap-3"><Button type="submit">Save</Button>{msg && <span className="text-sm">{msg}</span>}</div>
        </form>
      </Card>
      <DatabaseCard />
    </div>
  )
}
