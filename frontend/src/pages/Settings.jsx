import { useEffect, useState } from 'react'
import { api } from '../api'
import { Button, Card, inputClass } from '../components/ui'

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
      <h1 className="text-2xl font-semibold">Settings</h1>
      <Card title="Your name as banks write it">
        <form onSubmit={save} className="space-y-3">
          <input value={name} onChange={(e) => setName(e.target.value)} className={`${inputClass} w-full`}
            placeholder="ABDUR REHMAN, ABDUL REHMAN" />
          <p className="text-sm text-slate-500">
            Used to recognise money you move between <b>your own</b> accounts (Self Transfer), so it is not counted
            as spending. Banks spell names differently – write every spelling, separated by commas.
            Applies to SMS added from now on.
          </p>
          {oneWord.length > 0 && (
            <p className="rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-800">
              “{oneWord.join('”, “')}” is only one word and will be ignored – it would also match other people
              (e.g. “ABDUL” is in “ABDUL AZIZ”). Write the full name as it appears in your SMS.
            </p>
          )}
          <div className="flex items-center gap-3"><Button type="submit">Save</Button>{msg && <span className="text-sm">{msg}</span>}</div>
        </form>
      </Card>
    </div>
  )
}
