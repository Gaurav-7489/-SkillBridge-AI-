import { useEffect, useState } from 'react'
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { CalendarClock, ClipboardList, History, LayoutGrid, List, Plus, Trash2 } from 'lucide-react'
import api, { errorMessage } from '../services/api'
import useApi from '../hooks/useApi'
import { useToast } from '../context/ToastContext'
import { Badge, Button, Card, CardHeader, CardSkeleton, ConfirmDialog, EmptyState, ErrorState, Input, Modal, PageHeader, Select, StatCard, Tabs, Textarea, cx } from '../components/ui'
import { cap, fmtDate, fmtDateTime } from '../utils/format'

const STATUSES = ['saved', 'applied', 'assessment', 'interview', 'selected', 'rejected']
const TONE = { saved: 'slate', applied: 'brand', assessment: 'violet', interview: 'amber', selected: 'emerald', rejected: 'red' }
const COLOR = { saved: '#94a3b8', applied: '#2563eb', assessment: '#8b5cf6', interview: '#f59e0b', selected: '#10b981', rejected: '#ef4444' }
const EMPTY = { company: '', job_title: '', status: 'applied', applied_date: '', interview_date: '', job_url: '', notes: '' }
const toLocalInput = (d) => (d ? new Date(d).toISOString().slice(0, 16) : '')

function AppForm({ open, onClose, initial, onSaved }) {
  const toast = useToast()
  const [f, setF] = useState(EMPTY)
  const [errs, setErrs] = useState({})
  const [busy, setBusy] = useState(false)
  const [hist, setHist] = useState([])
  const editing = !!initial?.id
  // sync form when dialog opens
  useEffect(() => {
    if (!open) return
    setErrs({})
    setF(initial?.id ? { ...EMPTY, ...initial, applied_date: initial.applied_date || '', interview_date: toLocalInput(initial.interview_date), job_url: initial.job_url || '', notes: initial.notes || '' } : { ...EMPTY, ...(initial || {}) })
    setHist([])
    if (initial?.id) api.get(`/applications/${initial.id}`).then((r) => setHist(r.data.history || [])).catch(() => {})
  }, [open, initial?.id]) // eslint-disable-line
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const save = async () => {
    const er = {}
    if (!f.company.trim()) er.company = 'Company is required'
    if (!f.job_title.trim()) er.job_title = 'Job title is required'
    if (f.job_url && !/^https?:\/\//i.test(f.job_url)) er.job_url = 'Must start with http:// or https://'
    setErrs(er); if (Object.keys(er).length) return
    const body = { company: f.company.trim(), job_title: f.job_title.trim(), status: f.status, applied_date: f.applied_date || null, interview_date: f.interview_date ? new Date(f.interview_date).toISOString() : null, job_url: f.job_url || null, notes: f.notes || null }
    setBusy(true)
    try { if (editing) await api.put(`/applications/${initial.id}`, body); else await api.post('/applications', body); toast.success(editing ? 'Application updated' : 'Application added'); onSaved(); onClose() }
    catch (e) { toast.error(errorMessage(e)) } finally { setBusy(false) }
  }
  return (
    <Modal open={open} onClose={onClose} wide title={editing ? 'Edit application' : 'Add application'} footer={<><Button variant="secondary" onClick={onClose}>Cancel</Button><Button loading={busy} onClick={save}>{editing ? 'Save changes' : 'Add application'}</Button></>}>
      <div className="grid gap-4 sm:grid-cols-2">
        <Input id="company" label="Company" value={f.company} onChange={set('company')} error={errs.company} />
        <Input id="title" label="Job title" value={f.job_title} onChange={set('job_title')} error={errs.job_title} />
        <Select id="status" label="Status" value={f.status} onChange={set('status')}>{STATUSES.map((s) => <option key={s} value={s}>{cap(s)}</option>)}</Select>
        <Input id="applied" label="Date applied" type="date" value={f.applied_date} onChange={set('applied_date')} />
        <Input id="idate" label="Interview date & time" type="datetime-local" value={f.interview_date} onChange={set('interview_date')} />
        <Input id="url" label="Job URL" value={f.job_url} onChange={set('job_url')} error={errs.job_url} placeholder="https://" />
      </div>
      <div className="mt-4"><Textarea id="notes" label="Notes" value={f.notes} onChange={set('notes')} maxLength={4000} /></div>
      {hist.length > 0 && <div className="mt-4 border-t border-slate-100 pt-3"><p className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase text-slate-400"><History className="h-3.5 w-3.5" />History</p>
        <ul className="space-y-1 text-xs text-slate-600">{hist.map((h, i) => <li key={i}>{fmtDateTime(h.created_at)} — {h.from_status ? `${cap(h.from_status)} → ` : ''}<b>{cap(h.to_status)}</b></li>)}</ul></div>}
    </Modal>
  )
}

export default function Applications() {
  const toast = useToast()
  const { data: apps, loading, error, reload, setData } = useApi('/applications')
  const { data: stats, reload: reloadStats } = useApi('/applications/stats')
  const [view, setView] = useState('board')
  const [form, setForm] = useState({ open: false, initial: null })
  const [del, setDel] = useState(null)
  const [over, setOver] = useState(null)
  const refresh = () => { reload(); reloadStats() }

  const move = async (id, status) => {
    const a = apps.find((x) => x.id === id)
    if (!a || a.status === status) return
    setData(apps.map((x) => (x.id === id ? { ...x, status } : x))) // optimistic
    try { await api.put(`/applications/${id}`, { status }); reloadStats() } catch (e) { toast.error(errorMessage(e)); reload() }
  }
  const remove = async () => { try { await api.delete(`/applications/${del.id}`); toast.success('Application deleted'); setDel(null); refresh() } catch (e) { toast.error(errorMessage(e)) } }

  if (error) return <ErrorState message={error} onRetry={reload} />
  return (
    <div>
      <PageHeader title="Application Tracker" subtitle="Track every job from saved to selected. Drag cards between columns or use the status menu." actions={<><Tabs value={view} onChange={setView} tabs={[{ id: 'board', label: 'Board' }, { id: 'list', label: 'List' }]} /><Button icon={Plus} onClick={() => setForm({ open: true, initial: null })}>Add application</Button></>} />
      {stats && (
        <div className="mb-6 grid gap-4 md:grid-cols-4">
          <StatCard icon={ClipboardList} label="Total" value={stats.total} />
          <StatCard icon={ClipboardList} label="Submitted" value={stats.submitted} tone="violet" />
          <StatCard icon={CalendarClock} label="Interview rate" value={stats.interview_rate == null ? '—' : `${stats.interview_rate}%`} tone="amber" hint="of submitted applications" />
          <StatCard icon={ClipboardList} label="Selected" value={stats.by_status.selected} tone="emerald" hint={stats.offer_rate == null ? '' : `${stats.offer_rate}% of submitted`} />
        </div>)}
      {loading ? <CardSkeleton rows={5} /> : !apps.length ? <EmptyState icon={ClipboardList} title="No applications yet" message="Save jobs from the job board or add an application manually." action={<Button icon={Plus} onClick={() => setForm({ open: true, initial: null })}>Add application</Button>} /> : view === 'board' ? (
        <div className="flex gap-3 overflow-x-auto pb-2">
          {STATUSES.map((s) => { const col = apps.filter((a) => a.status === s); return (
            <div key={s} onDragOver={(e) => { e.preventDefault(); setOver(s) }} onDragLeave={() => setOver(null)} onDrop={(e) => { e.preventDefault(); setOver(null); move(Number(e.dataTransfer.getData('text/plain')), s) }}
              className={cx('min-h-48 w-60 shrink-0 rounded-2xl p-2.5 transition', over === s ? 'bg-brand-100/70' : 'bg-slate-100/70')}>
              <div className="mb-2 flex items-center justify-between px-1"><span className="flex items-center gap-2 text-sm font-semibold text-navy-900"><span className="h-2 w-2 rounded-full" style={{ background: COLOR[s] }} />{cap(s)}</span><span className="text-xs text-slate-400">{col.length}</span></div>
              <div className="space-y-2">{col.map((a) => (
                <div key={a.id} draggable onDragStart={(e) => e.dataTransfer.setData('text/plain', String(a.id))} className="cursor-grab rounded-xl border border-slate-200 bg-white p-3 shadow-sm active:cursor-grabbing">
                  <button className="block w-full text-left" onClick={() => setForm({ open: true, initial: a })}><p className="truncate text-sm font-semibold text-navy-900">{a.job_title}</p><p className="truncate text-xs text-slate-500">{a.company}</p></button>
                  {a.interview_date && <p className="mt-1.5 flex items-center gap-1 text-[11px] text-amber-700"><CalendarClock className="h-3 w-3" />{fmtDateTime(a.interview_date)}</p>}
                  {a.applied_date && <p className="mt-1 text-[11px] text-slate-400">Applied {fmtDate(a.applied_date)}</p>}
                  <select aria-label={`Move ${a.job_title} to`} value={a.status} onChange={(e) => move(a.id, e.target.value)} className="mt-2 w-full rounded-lg border border-slate-200 bg-slate-50 px-1.5 py-1 text-xs text-slate-600">{STATUSES.map((x) => <option key={x} value={x}>{cap(x)}</option>)}</select>
                </div>))}</div>
            </div>) })}
        </div>
      ) : (
        <Card className="overflow-x-auto p-0"><table className="w-full min-w-[640px] text-left text-sm"><thead className="border-b border-slate-100 text-xs uppercase text-slate-400"><tr>{['Job', 'Company', 'Status', 'Applied', 'Interview', ''].map((h) => <th key={h} className="px-4 py-3 font-medium">{h}</th>)}</tr></thead>
          <tbody className="divide-y divide-slate-100">{apps.map((a) => (
            <tr key={a.id} className="hover:bg-slate-50"><td className="px-4 py-3"><button className="font-medium text-navy-900 hover:text-brand-600" onClick={() => setForm({ open: true, initial: a })}>{a.job_title}</button></td><td className="px-4 py-3 text-slate-600">{a.company}</td>
              <td className="px-4 py-3"><Badge tone={TONE[a.status]}>{cap(a.status)}</Badge></td><td className="px-4 py-3 text-slate-500">{fmtDate(a.applied_date)}</td><td className="px-4 py-3 text-slate-500">{a.interview_date ? fmtDateTime(a.interview_date) : '—'}</td>
              <td className="px-4 py-3 text-right"><button aria-label={`Delete ${a.job_title}`} onClick={() => setDel(a)} className="rounded-lg p-1.5 text-slate-400 hover:bg-red-50 hover:text-red-600"><Trash2 className="h-4 w-4" /></button></td></tr>))}</tbody></table></Card>
      )}
      {stats && stats.total > 0 && <Card className="mt-6"><CardHeader title="Applications by status" /><div className="h-48"><ResponsiveContainer><BarChart data={STATUSES.map((s) => ({ status: cap(s), count: stats.by_status[s], s }))}><CartesianGrid vertical={false} stroke="#e2e8f0" /><XAxis dataKey="status" fontSize={12} tickLine={false} /><YAxis allowDecimals={false} width={28} fontSize={12} tickLine={false} axisLine={false} /><Tooltip /><Bar dataKey="count" radius={6}>{STATUSES.map((s) => <Cell key={s} fill={COLOR[s]} />)}</Bar></BarChart></ResponsiveContainer></div></Card>}
      <AppForm open={form.open} initial={form.initial} onClose={() => setForm({ open: false, initial: null })} onSaved={refresh} />
      <ConfirmDialog open={!!del} danger title="Delete application?" message={`${del?.job_title} at ${del?.company} and its history will be removed.`} confirmLabel="Delete" onConfirm={remove} onClose={() => setDel(null)} />
    </div>
  )
}
