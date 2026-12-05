import { useEffect, useState } from 'react'
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { BookOpen, Briefcase, ClipboardList, Flag, HelpCircle, Mic, Pencil, Plus, Search, Sparkles, Trash2, Users } from 'lucide-react'
import api, { errorMessage } from '../../services/api'
import useApi from '../../hooks/useApi'
import { useToast } from '../../context/ToastContext'
import { useAuth } from '../../context/AuthContext'
import { Badge, Button, Card, CardHeader, CardSkeleton, ConfirmDialog, EmptyState, ErrorState, Input, Modal, PageHeader, Pagination, Select, StatCard, Textarea, CHART_COLORS } from '../../components/ui'
import { cap, fmtDate, timeAgo } from '../../utils/format'

const useCrud = (path, reload, toast) => ({
  save: async (id, body) => { try { id ? await api.put(`${path}/${id}`, body) : await api.post(path, body); toast.success('Saved'); reload(); return true } catch (e) { toast.error(errorMessage(e)); return false } },
  remove: async (id) => { try { await api.delete(`${path}/${id}`); toast.success('Deleted'); reload(); return true } catch (e) { toast.error(errorMessage(e)); return false } },
})
const Table = ({ heads, children }) => <Card className="overflow-x-auto p-0"><table className="w-full min-w-[640px] text-left text-sm"><thead className="border-b border-slate-100 text-xs uppercase text-slate-400"><tr>{heads.map((h) => <th key={h} className="px-4 py-3 font-medium">{h}</th>)}</tr></thead><tbody className="divide-y divide-slate-100">{children}</tbody></table></Card>
const Actions = ({ onEdit, onDelete, name }) => <td className="whitespace-nowrap px-4 py-3 text-right"><button aria-label={`Edit ${name}`} onClick={onEdit} className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-brand-600"><Pencil className="h-4 w-4" /></button><button aria-label={`Delete ${name}`} onClick={onDelete} className="rounded-lg p-1.5 text-slate-400 hover:bg-red-50 hover:text-red-600"><Trash2 className="h-4 w-4" /></button></td>
const SearchBox = ({ value, onChange, placeholder }) => <div className="relative"><Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" /><input aria-label={placeholder} value={value} onChange={(e) => onChange(e.target.value)} placeholder={placeholder} className="w-64 rounded-xl border border-slate-200 bg-white py-2 pl-9 pr-3 text-sm" /></div>

/* ---------------------------------------------------------------- overview */
export function AdminOverview() {
  const { data, loading, error, reload } = useApi('/admin/dashboard')
  const { data: an } = useApi('/admin/analytics')
  if (loading) return <CardSkeleton rows={5} />
  if (error) return <ErrorState message={error} onRetry={reload} />
  const t = data.totals
  return (
    <div>
      <PageHeader title="Admin overview" subtitle="Platform activity, computed from the database." />
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard icon={Users} label="Students" value={t.students} hint={`${t.active_students} active`} />
        <StatCard icon={Briefcase} label="Jobs" value={t.jobs} hint={`${t.active_jobs} active`} tone="violet" />
        <StatCard icon={Sparkles} label="Skills" value={t.skills} tone="emerald" />
        <StatCard icon={BookOpen} label="Resources" value={t.resources} tone="amber" />
        <StatCard icon={ClipboardList} label="Resumes uploaded" value={t.resumes} />
        <StatCard icon={Mic} label="Interviews completed" value={t.interviews_completed} tone="violet" />
        <StatCard icon={ClipboardList} label="Applications tracked" value={t.applications} tone="emerald" />
        <StatCard icon={Flag} label="Open reports" value={t.open_reports} tone={t.open_reports ? 'red' : 'slate'} />
      </div>
      {an && <div className="mt-6 grid gap-6 lg:grid-cols-2">
        <Card><CardHeader title="Student sign-ups" subtitle="Last 30 days" /><div className="h-56"><ResponsiveContainer><LineChart data={an.signups_last_30_days}><CartesianGrid vertical={false} stroke={CHART_COLORS.grid} /><XAxis dataKey="day" fontSize={11} tickFormatter={(d) => d.slice(5)} tickLine={false} interval={4} /><YAxis allowDecimals={false} width={26} fontSize={12} tickLine={false} axisLine={false} /><Tooltip /><Line dataKey="count" name="Sign-ups" stroke={CHART_COLORS.brand} strokeWidth={2.5} dot={false} /></LineChart></ResponsiveContainer></div></Card>
        <Card><CardHeader title="Most common skills in uploaded resumes" />{an.top_detected_skills.length ? <div className="h-72"><ResponsiveContainer><BarChart data={an.top_detected_skills} layout="vertical"><CartesianGrid horizontal={false} stroke={CHART_COLORS.grid} /><XAxis type="number" allowDecimals={false} fontSize={12} tickLine={false} /><YAxis type="category" dataKey="name" width={110} interval={0} fontSize={12} tickLine={false} axisLine={false} /><Tooltip /><Bar dataKey="count" fill={CHART_COLORS.brand} radius={4} /></BarChart></ResponsiveContainer></div> : <p className="text-sm text-slate-500">No resumes analysed yet.</p>}</Card>
        <Card><CardHeader title="Jobs by role family" /><div className="h-56"><ResponsiveContainer><BarChart data={an.jobs_by_role}><CartesianGrid vertical={false} stroke={CHART_COLORS.grid} /><XAxis dataKey="role" fontSize={11} tickLine={false} interval={0} angle={-20} textAnchor="end" height={60} /><YAxis allowDecimals={false} width={26} fontSize={12} tickLine={false} axisLine={false} /><Tooltip /><Bar dataKey="count" fill={CHART_COLORS.violet} radius={4} /></BarChart></ResponsiveContainer></div></Card>
        <Card><CardHeader title="Averages" /><dl className="space-y-3 text-sm"><div className="flex justify-between"><dt className="text-slate-500">Avg resume completeness</dt><dd className="font-semibold text-navy-900">{an.avg_resume_completeness ?? '—'}</dd></div><div className="flex justify-between"><dt className="text-slate-500">Avg mock-interview score</dt><dd className="font-semibold text-navy-900">{an.avg_interview_score ?? '—'}</dd></div>
          {Object.entries(an.applications_by_status).map(([k, v]) => <div key={k} className="flex justify-between"><dt className="text-slate-500">Applications · {cap(k)}</dt><dd className="font-semibold text-navy-900">{v}</dd></div>)}</dl></Card>
      </div>}
      <Card className="mt-6"><CardHeader title="Recent admin activity" />{data.recent_activity.length ? <ul className="divide-y divide-slate-100 text-sm">{data.recent_activity.map((a) => <li key={a.id} className="flex justify-between py-2"><span><b className="text-navy-900">{a.action}</b> <span className="text-slate-500">{a.target_type} {a.target_id ?? ''}</span></span><span className="text-xs text-slate-400">{timeAgo(a.at)}</span></li>)}</ul> : <p className="text-sm text-slate-500">No activity yet.</p>}</Card>
    </div>
  )
}

/* ------------------------------------------------------------------- users */
export function AdminUsers() {
  const toast = useToast(); const { user: me } = useAuth()
  const [q, setQ] = useState(''); const [role, setRole] = useState(''); const [page, setPage] = useState(1); const [del, setDel] = useState(null)
  const { data, loading, error, reload } = useApi('/admin/users', { q: q || undefined, role: role || undefined, page, page_size: 15 })
  useEffect(() => setPage(1), [q, role])
  const patch = async (u, body) => { try { await api.put(`/admin/users/${u.id}`, body); toast.success('User updated'); reload() } catch (e) { toast.error(errorMessage(e)) } }
  const remove = async () => { try { await api.delete(`/admin/users/${del.id}`); toast.success('User deleted'); setDel(null); reload() } catch (e) { toast.error(errorMessage(e)); setDel(null) } }
  return (
    <div><PageHeader title="Students & users" actions={<><SearchBox value={q} onChange={setQ} placeholder="Search name or email" /><Select aria-label="Role" value={role} onChange={(e) => setRole(e.target.value)}><option value="">All roles</option><option value="student">Students</option><option value="admin">Admins</option></Select></>} />
      {error ? <ErrorState message={error} onRetry={reload} /> : loading && !data ? <CardSkeleton rows={6} /> : !data.items.length ? <EmptyState title="No users match" /> : <>
        <Table heads={['Name', 'Email', 'Role', 'Status', 'Joined', 'Last login', '']}>{data.items.map((u) => (
          <tr key={u.id}><td className="px-4 py-3 font-medium text-navy-900">{u.full_name}</td><td className="px-4 py-3 text-slate-600">{u.email}</td><td className="px-4 py-3"><Badge tone={u.role === 'admin' ? 'violet' : 'slate'}>{u.role}</Badge></td><td className="px-4 py-3"><Badge tone={u.is_active ? 'emerald' : 'red'}>{u.is_active ? 'active' : 'disabled'}</Badge></td><td className="px-4 py-3 text-slate-500">{fmtDate(u.created_at)}</td><td className="px-4 py-3 text-slate-500">{u.last_login_at ? timeAgo(u.last_login_at) : 'never'}</td>
            <td className="whitespace-nowrap px-4 py-3 text-right">{u.id !== me?.id && <><Button size="sm" variant="secondary" onClick={() => patch(u, { is_active: !u.is_active })}>{u.is_active ? 'Disable' : 'Enable'}</Button> <button aria-label={`Delete ${u.email}`} onClick={() => setDel(u)} className="rounded-lg p-1.5 text-slate-400 hover:bg-red-50 hover:text-red-600"><Trash2 className="h-4 w-4" /></button></>}</td></tr>))}</Table>
        <Pagination page={page} pages={data.pages} onChange={setPage} /></>}
      <ConfirmDialog open={!!del} danger title="Delete user?" message={`${del?.email} and all their data (resumes, applications, interviews) will be permanently removed.`} confirmLabel="Delete" onConfirm={remove} onClose={() => setDel(null)} />
    </div>)
}

/* -------------------------------------------------------------------- jobs */
const JOB0 = { title: '', role_family: '', company: '', location: 'Remote', work_mode: 'remote', employment_type: 'full-time', experience_min: 0, experience_level: 'entry', salary_range: '', description: '', responsibilities: '', qualifications: '', is_active: true, skills: [] }
export function AdminJobs() {
  const toast = useToast()
  const [q, setQ] = useState(''); const [page, setPage] = useState(1); const [edit, setEdit] = useState(null); const [del, setDel] = useState(null)
  const { data, loading, error, reload } = useApi('/admin/jobs', { q: q || undefined, page, page_size: 15 })
  const { data: skills } = useApi('/admin/skills')
  useEffect(() => setPage(1), [q])
  const crud = useCrud('/jobs', reload, toast)
  return (
    <div><PageHeader title="Job listings" subtitle="Seeded jobs are fictional samples (marked ‘sample’). Add real listings here." actions={<><SearchBox value={q} onChange={setQ} placeholder="Search jobs" /><Button icon={Plus} onClick={() => setEdit(JOB0)}>Add job</Button></>} />
      {error ? <ErrorState message={error} onRetry={reload} /> : loading && !data ? <CardSkeleton rows={6} /> : <>
        <Table heads={['Title', 'Company', 'Role family', 'Level', 'Skills', 'Status', '']}>{data.items.map((j) => (
          <tr key={j.id}><td className="px-4 py-3 font-medium text-navy-900">{j.title} {j.is_sample && <Badge className="ml-1">sample</Badge>}</td><td className="px-4 py-3 text-slate-600">{j.company}</td><td className="px-4 py-3 text-slate-600">{j.role_family}</td><td className="px-4 py-3 text-slate-600">{cap(j.experience_level)}</td><td className="px-4 py-3 text-slate-500">{j.skills.length}</td><td className="px-4 py-3"><Badge tone={j.is_active ? 'emerald' : 'slate'}>{j.is_active ? 'active' : 'inactive'}</Badge></td>
            <Actions name={j.title} onEdit={() => setEdit({ ...j, salary_range: j.salary_range || '', responsibilities: (j.responsibilities || []).join('\n'), qualifications: (j.qualifications || []).join('\n') })} onDelete={() => setDel(j)} /></tr>))}</Table>
        <Pagination page={page} pages={data.pages} onChange={setPage} /></>}
      <JobForm job={edit} skills={skills || []} onClose={() => setEdit(null)} onSave={async (b) => { if (await crud.save(edit.id, b)) setEdit(null) }} />
      <ConfirmDialog open={!!del} danger title="Delete job?" message={`“${del?.title}” will be removed along with saved-job and match records.`} confirmLabel="Delete" onConfirm={async () => { await crud.remove(del.id); setDel(null) }} onClose={() => setDel(null)} />
    </div>)
}
function JobForm({ job, skills, onClose, onSave }) {
  const [f, setF] = useState(JOB0); const [errs, setErrs] = useState({}); const [pick, setPick] = useState('')
  useEffect(() => { if (job) { setF(job); setErrs({}) } }, [job])
  if (!job) return null
  const set = (k) => (e) => setF({ ...f, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })
  const addSkill = () => { const id = Number(pick); if (id && !f.skills.some((s) => s.skill_id === id)) setF({ ...f, skills: [...f.skills, { skill_id: id, name: skills.find((s) => s.id === id)?.name, is_required: true, importance: 3, min_level: 2 }] }); setPick('') }
  const upd = (i, k, v) => setF({ ...f, skills: f.skills.map((s, n) => (n === i ? { ...s, [k]: v } : s)) })
  const submit = () => {
    const er = {}
    if (f.title.trim().length < 3) er.title = 'At least 3 characters'
    if (!f.company.trim()) er.company = 'Required'
    if (!f.role_family.trim()) er.role_family = 'Required'
    if (f.description.trim().length < 20) er.description = 'At least 20 characters'
    setErrs(er); if (Object.keys(er).length) return
    const lines = (s) => String(s).split('\n').map((x) => x.trim()).filter(Boolean)
    onSave({ title: f.title.trim(), role_family: f.role_family.trim(), company: f.company.trim(), location: f.location || 'Remote', work_mode: f.work_mode, employment_type: f.employment_type || 'full-time', experience_min: Number(f.experience_min) || 0, experience_level: f.experience_level, salary_range: f.salary_range || null, description: f.description.trim(), responsibilities: lines(f.responsibilities), qualifications: lines(f.qualifications), is_active: f.is_active, skills: f.skills.map(({ skill_id, is_required, importance, min_level }) => ({ skill_id, is_required, importance: Number(importance), min_level: Number(min_level) })) })
  }
  return (
    <Modal open wide onClose={onClose} title={job.id ? 'Edit job' : 'Add job'} footer={<><Button variant="secondary" onClick={onClose}>Cancel</Button><Button onClick={submit}>Save job</Button></>}>
      <div className="grid gap-4 sm:grid-cols-2">
        <Input id="j-title" label="Title" value={f.title} onChange={set('title')} error={errs.title} /><Input id="j-co" label="Company" value={f.company} onChange={set('company')} error={errs.company} />
        <Input id="j-role" label="Role family" value={f.role_family} onChange={set('role_family')} error={errs.role_family} hint="e.g. Backend Developer" /><Input id="j-loc" label="Location" value={f.location} onChange={set('location')} />
        <Select id="j-mode" label="Work mode" value={f.work_mode} onChange={set('work_mode')}><option value="onsite">On-site</option><option value="hybrid">Hybrid</option><option value="remote">Remote</option></Select>
        <Select id="j-lvl" label="Experience level" value={f.experience_level} onChange={set('experience_level')}><option value="internship">Internship</option><option value="entry">Entry</option><option value="mid">Mid</option><option value="senior">Senior</option></Select>
        <Input id="j-exp" label="Min. experience (years)" type="number" min="0" value={f.experience_min} onChange={set('experience_min')} /><Input id="j-sal" label="Salary range (optional)" value={f.salary_range} onChange={set('salary_range')} />
      </div>
      <div className="mt-4 space-y-4"><Textarea id="j-desc" label="Description" value={f.description} onChange={set('description')} error={errs.description} />
        <div className="grid gap-4 sm:grid-cols-2"><Textarea id="j-resp" label="Responsibilities (one per line)" value={f.responsibilities} onChange={set('responsibilities')} /><Textarea id="j-qual" label="Qualifications (one per line)" value={f.qualifications} onChange={set('qualifications')} /></div></div>
      <div className="mt-4"><p className="mb-2 text-sm font-medium text-slate-700">Required & optional skills</p>
        <div className="flex gap-2"><select aria-label="Skill to add" value={pick} onChange={(e) => setPick(e.target.value)} className="flex-1 rounded-xl border border-slate-200 px-3 py-2 text-sm"><option value="">Select a skill…</option>{skills.filter((s) => !f.skills.some((x) => x.skill_id === s.id)).map((s) => <option key={s.id} value={s.id}>{s.name} ({s.category})</option>)}</select><Button variant="secondary" onClick={addSkill}>Add</Button></div>
        <ul className="mt-3 space-y-2">{f.skills.map((s, i) => (
          <li key={s.skill_id} className="flex flex-wrap items-center gap-3 rounded-xl border border-slate-200 px-3 py-2 text-sm"><span className="min-w-28 flex-1 font-medium text-navy-900">{s.name}</span>
            <label className="flex items-center gap-1.5 text-xs"><input type="checkbox" checked={s.is_required} onChange={(e) => upd(i, 'is_required', e.target.checked)} />Required</label>
            <label className="flex items-center gap-1.5 text-xs">Importance<select value={s.importance} onChange={(e) => upd(i, 'importance', e.target.value)} className="rounded border border-slate-200 px-1 py-0.5">{[1, 2, 3, 4, 5].map((n) => <option key={n}>{n}</option>)}</select></label>
            <label className="flex items-center gap-1.5 text-xs">Min level<select value={s.min_level} onChange={(e) => upd(i, 'min_level', e.target.value)} className="rounded border border-slate-200 px-1 py-0.5">{[1, 2, 3, 4].map((n) => <option key={n}>{n}</option>)}</select></label>
            <button aria-label={`Remove ${s.name}`} onClick={() => setF({ ...f, skills: f.skills.filter((_, n) => n !== i) })} className="text-slate-400 hover:text-red-600"><Trash2 className="h-4 w-4" /></button></li>))}</ul></div>
      <label className="mt-4 flex items-center gap-2 text-sm"><input type="checkbox" checked={f.is_active} onChange={set('is_active')} className="accent-brand-600" />Active (visible to students)</label>
    </Modal>)
}

/* ------------------------------------------------------------------ skills */
const SK0 = { name: '', category: '', skill_type: 'technical', aliases: '', difficulty: 2, est_hours: 20, topics: '', prerequisites: '', description: '', is_active: true }
export function AdminSkills() {
  const toast = useToast(); const { data, loading, error, reload } = useApi('/admin/skills'); const [edit, setEdit] = useState(null); const [del, setDel] = useState(null); const [q, setQ] = useState('')
  const crud = useCrud('/admin/skills', reload, toast)
  const list = (data || []).filter((s) => !q || s.name.toLowerCase().includes(q.toLowerCase()) || s.category.toLowerCase().includes(q.toLowerCase()))
  const csv = (s) => String(s).split(',').map((x) => x.trim()).filter(Boolean)
  const save = async () => {
    if (!edit.name.trim() || edit.category.trim().length < 2) return toast.error('Name and category are required')
    const body = { name: edit.name.trim(), category: edit.category.trim(), skill_type: edit.skill_type, aliases: csv(edit.aliases), difficulty: Number(edit.difficulty), est_hours: Number(edit.est_hours), topics: csv(edit.topics), prerequisites: csv(edit.prerequisites), description: edit.description || null, is_active: edit.is_active }
    if (await crud.save(edit.id, body)) setEdit(null)
  }
  const set = (k) => (e) => setEdit({ ...edit, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })
  return (
    <div><PageHeader title="Skills taxonomy" subtitle="Skills drive resume detection, job requirements, gap analysis and roadmaps." actions={<><SearchBox value={q} onChange={setQ} placeholder="Filter skills" /><Button icon={Plus} onClick={() => setEdit(SK0)}>Add skill</Button></>} />
      {error ? <ErrorState message={error} onRetry={reload} /> : loading ? <CardSkeleton rows={6} /> : <Table heads={['Skill', 'Category', 'Type', 'Difficulty', 'Est. hours', 'Active', '']}>{list.map((s) => (
        <tr key={s.id}><td className="px-4 py-3 font-medium text-navy-900">{s.name}</td><td className="px-4 py-3 text-slate-600">{s.category}</td><td className="px-4 py-3 text-slate-600">{s.skill_type}</td><td className="px-4 py-3 text-slate-600">{s.difficulty}/5</td><td className="px-4 py-3 text-slate-600">{s.est_hours}</td><td className="px-4 py-3"><Badge tone={s.is_active ? 'emerald' : 'slate'}>{s.is_active ? 'yes' : 'no'}</Badge></td>
          <Actions name={s.name} onEdit={() => setEdit({ ...SK0, ...s, aliases: (s.aliases || []).join(', '), topics: (s.topics || []).join(', '), prerequisites: (s.prerequisites || []).join(', '), description: s.description || '' })} onDelete={() => setDel(s)} /></tr>))}</Table>}
      {edit && <Modal open wide onClose={() => setEdit(null)} title={edit.id ? 'Edit skill' : 'Add skill'} footer={<><Button variant="secondary" onClick={() => setEdit(null)}>Cancel</Button><Button onClick={save}>Save skill</Button></>}>
        <div className="grid gap-4 sm:grid-cols-2"><Input id="s-name" label="Name" value={edit.name} onChange={set('name')} /><Input id="s-cat" label="Category" value={edit.category} onChange={set('category')} />
          <Select id="s-type" label="Type" value={edit.skill_type} onChange={set('skill_type')}><option value="technical">Technical</option><option value="soft">Soft</option></Select><Input id="s-diff" label="Difficulty (1–5)" type="number" min="1" max="5" value={edit.difficulty} onChange={set('difficulty')} />
          <Input id="s-hrs" label="Estimated hours to learn" type="number" min="1" value={edit.est_hours} onChange={set('est_hours')} /><Input id="s-alias" label="Aliases (comma separated)" value={edit.aliases} onChange={set('aliases')} />
          <Input id="s-top" label="Topics (comma separated)" value={edit.topics} onChange={set('topics')} /><Input id="s-pre" label="Prerequisites (skill names, comma separated)" value={edit.prerequisites} onChange={set('prerequisites')} /></div>
        <div className="mt-4"><Textarea id="s-desc" label="Description" value={edit.description} onChange={set('description')} /></div></Modal>}
      <ConfirmDialog open={!!del} danger title="Delete skill?" message={`“${del?.name}” will be removed from jobs, resumes and resources that reference it.`} confirmLabel="Delete" onConfirm={async () => { await crud.remove(del.id); setDel(null) }} onClose={() => setDel(null)} />
    </div>)
}

/* --------------------------------------------------------------- resources */
const R0 = { skill_id: '', title: '', url: '', provider: '', resource_type: 'documentation', level: 'beginner', is_free: true }
export function AdminResources() {
  const toast = useToast(); const { data, loading, error, reload } = useApi('/admin/resources'); const { data: skills } = useApi('/admin/skills')
  const [edit, setEdit] = useState(null); const [del, setDel] = useState(null); const [q, setQ] = useState(''); const crud = useCrud('/admin/resources', reload, toast)
  const list = (data || []).filter((r) => !q || `${r.title} ${r.skill} ${r.provider}`.toLowerCase().includes(q.toLowerCase()))
  const set = (k) => (e) => setEdit({ ...edit, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })
  const save = async () => {
    if (!edit.skill_id || !edit.title.trim() || !edit.provider.trim()) return toast.error('Skill, title and provider are required')
    if (!/^https?:\/\//i.test(edit.url)) return toast.error('URL must start with http:// or https://')
    if (await crud.save(edit.id, { ...edit, skill_id: Number(edit.skill_id) })) setEdit(null)
  }
  return (
    <div><PageHeader title="Learning resources" subtitle="Only add links you have opened and checked. The ‘verified’ badge is set by the link-check script, not by hand." actions={<><SearchBox value={q} onChange={setQ} placeholder="Filter resources" /><Button icon={Plus} onClick={() => setEdit(R0)}>Add resource</Button></>} />
      {error ? <ErrorState message={error} onRetry={reload} /> : loading ? <CardSkeleton rows={6} /> : <Table heads={['Skill', 'Title', 'Provider', 'Type', 'Level', 'Link check', '']}>{list.map((r) => (
        <tr key={r.id}><td className="px-4 py-3 font-medium text-navy-900">{r.skill}</td><td className="px-4 py-3"><a href={r.url} target="_blank" rel="noreferrer noopener" className="text-brand-600 hover:underline">{r.title}</a></td><td className="px-4 py-3 text-slate-600">{r.provider}</td><td className="px-4 py-3 text-slate-600">{r.resource_type}</td><td className="px-4 py-3 text-slate-600">{r.level}</td><td className="px-4 py-3">{r.is_verified ? <Badge tone="emerald">verified {fmtDate(r.verified_on)}</Badge> : <Badge>not checked</Badge>}</td>
          <Actions name={r.title} onEdit={() => setEdit({ ...r })} onDelete={() => setDel(r)} /></tr>))}</Table>}
      {edit && <Modal open wide onClose={() => setEdit(null)} title={edit.id ? 'Edit resource' : 'Add resource'} footer={<><Button variant="secondary" onClick={() => setEdit(null)}>Cancel</Button><Button onClick={save}>Save resource</Button></>}>
        <div className="grid gap-4 sm:grid-cols-2"><Select id="r-skill" label="Skill" value={edit.skill_id} onChange={set('skill_id')}><option value="">Select…</option>{(skills || []).map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}</Select><Input id="r-prov" label="Provider" value={edit.provider} onChange={set('provider')} />
          <Input id="r-title" label="Title" value={edit.title} onChange={set('title')} /><Input id="r-url" label="URL" value={edit.url} onChange={set('url')} placeholder="https://" />
          <Select id="r-type" label="Type" value={edit.resource_type} onChange={set('resource_type')}>{['documentation', 'course', 'tutorial', 'video', 'book', 'practice', 'article'].map((t) => <option key={t}>{t}</option>)}</Select><Select id="r-lvl" label="Level" value={edit.level} onChange={set('level')}>{['beginner', 'intermediate', 'advanced'].map((t) => <option key={t}>{t}</option>)}</Select></div>
        <label className="mt-4 flex items-center gap-2 text-sm"><input type="checkbox" checked={edit.is_free} onChange={set('is_free')} className="accent-brand-600" />Free to access</label></Modal>}
      <ConfirmDialog open={!!del} danger title="Delete resource?" message={`“${del?.title}” will be removed from roadmaps.`} confirmLabel="Delete" onConfirm={async () => { await crud.remove(del.id); setDel(null) }} onClose={() => setDel(null)} />
    </div>)
}

/* --------------------------------------------------------------- questions */
const Q0 = { role_family: '', category: 'technical', difficulty: 'medium', question_text: '', key_points: '', reference_answer: '', is_active: true }
const kpToText = (kp) => (kp || []).map((k) => `${k.concept}: ${k.keywords.join(', ')}`).join('\n')
const textToKp = (t) => t.split('\n').map((l) => l.trim()).filter(Boolean).map((l) => { const [c, ...rest] = l.split(':'); return { concept: c.trim(), keywords: rest.join(':').split(',').map((x) => x.trim()).filter(Boolean) } })
export function AdminQuestions() {
  const toast = useToast(); const [cat, setCat] = useState(''); const [page, setPage] = useState(1); const [edit, setEdit] = useState(null); const [del, setDel] = useState(null)
  const { data, loading, error, reload } = useApi('/admin/questions', { category: cat || undefined, page, page_size: 15 }); const crud = useCrud('/admin/questions', reload, toast)
  useEffect(() => setPage(1), [cat])
  const set = (k) => (e) => setEdit({ ...edit, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })
  const save = async () => {
    if (edit.question_text.trim().length < 10) return toast.error('Question is too short')
    const kp = textToKp(edit.key_points)
    if (kp.some((k) => !k.keywords.length)) return toast.error('Each key point needs “concept: keyword, keyword”')
    if (await crud.save(edit.id, { ...edit, role_family: edit.role_family || null, key_points: kp, reference_answer: edit.reference_answer || null })) setEdit(null)
  }
  return (
    <div><PageHeader title="Interview questions" subtitle="Key points (concept + keywords) are what the rubric evaluator scores answers against." actions={<><Select aria-label="Category" value={cat} onChange={(e) => setCat(e.target.value)}><option value="">All categories</option>{['technical', 'hr', 'behavioural', 'situational'].map((c) => <option key={c} value={c}>{cap(c)}</option>)}</Select><Button icon={Plus} onClick={() => setEdit(Q0)}>Add question</Button></>} />
      {error ? <ErrorState message={error} onRetry={reload} /> : loading && !data ? <CardSkeleton rows={6} /> : <>
        <Table heads={['Question', 'Category', 'Difficulty', 'Role', 'Key points', '']}>{data.items.map((q) => (
          <tr key={q.id}><td className="max-w-md px-4 py-3 text-navy-900">{q.question_text}</td><td className="px-4 py-3"><Badge tone="brand">{q.category}</Badge></td><td className="px-4 py-3 text-slate-600">{q.difficulty}</td><td className="px-4 py-3 text-slate-600">{q.role_family || 'General'}</td><td className="px-4 py-3 text-slate-500">{q.key_points.length}</td>
            <Actions name="question" onEdit={() => setEdit({ ...q, role_family: q.role_family || '', key_points: kpToText(q.key_points), reference_answer: q.reference_answer || '' })} onDelete={() => setDel(q)} /></tr>))}</Table>
        <Pagination page={page} pages={data.pages} onChange={setPage} /></>}
      {edit && <Modal open wide onClose={() => setEdit(null)} title={edit.id ? 'Edit question' : 'Add question'} footer={<><Button variant="secondary" onClick={() => setEdit(null)}>Cancel</Button><Button onClick={save}>Save question</Button></>}>
        <div className="grid gap-4 sm:grid-cols-3"><Select id="q-cat" label="Category" value={edit.category} onChange={set('category')}>{['technical', 'hr', 'behavioural', 'situational'].map((c) => <option key={c} value={c}>{cap(c)}</option>)}</Select><Select id="q-diff" label="Difficulty" value={edit.difficulty} onChange={set('difficulty')}>{['easy', 'medium', 'hard'].map((c) => <option key={c} value={c}>{cap(c)}</option>)}</Select><Input id="q-role" label="Role family (blank = general)" value={edit.role_family} onChange={set('role_family')} /></div>
        <div className="mt-4 space-y-4"><Textarea id="q-text" label="Question" value={edit.question_text} onChange={set('question_text')} /><Textarea id="q-kp" label="Key points — one per line: concept: keyword, keyword" value={edit.key_points} onChange={set('key_points')} rows={4} /><Textarea id="q-ref" label="Reference answer (shown after answering)" value={edit.reference_answer} onChange={set('reference_answer')} /></div></Modal>}
      <ConfirmDialog open={!!del} danger title="Delete question?" message="Past interview answers keep their text but lose the link to this question." confirmLabel="Delete" onConfirm={async () => { await crud.remove(del.id); setDel(null) }} onClose={() => setDel(null)} />
    </div>)
}

/* ----------------------------------------------------------------- reports */
export function AdminReports() {
  const toast = useToast(); const [status, setStatus] = useState('open'); const { data, loading, error, reload } = useApi('/admin/reports', { status: status || undefined })
  const act = async (r, s) => { try { await api.put(`/admin/reports/${r.id}`, { status: s }); toast.success(`Report ${s}`); reload() } catch (e) { toast.error(errorMessage(e)) } }
  return (
    <div><PageHeader title="Reported content" subtitle="Students can flag inaccurate jobs, resources or questions." actions={<Select aria-label="Status" value={status} onChange={(e) => setStatus(e.target.value)}><option value="open">Open</option><option value="resolved">Resolved</option><option value="dismissed">Dismissed</option><option value="">All</option></Select>} />
      {error ? <ErrorState message={error} onRetry={reload} /> : loading ? <CardSkeleton rows={3} /> : !data.length ? <EmptyState icon={Flag} title="No reports" message="Nothing has been reported in this view." /> : <div className="space-y-3">{data.map((r) => (
        <Card key={r.id}><div className="flex flex-wrap items-start justify-between gap-3"><div><div className="flex items-center gap-2"><Badge tone="amber">{r.target_type}</Badge><Badge tone={r.status === 'open' ? 'red' : 'slate'}>{r.status}</Badge></div><p className="mt-2 font-medium text-navy-900">{r.target_label || `(deleted ${r.target_type} #${r.target_id})`}</p><p className="mt-1 text-sm text-slate-600">“{r.reason}”</p><p className="mt-1 text-xs text-slate-400">by {r.reporter || 'unknown'} · {timeAgo(r.created_at)}</p></div>
          {r.status === 'open' && <div className="flex gap-2"><Button size="sm" onClick={() => act(r, 'resolved')}>Resolve</Button><Button size="sm" variant="secondary" onClick={() => act(r, 'dismissed')}>Dismiss</Button></div>}</div></Card>))}</div>}
    </div>)
}
