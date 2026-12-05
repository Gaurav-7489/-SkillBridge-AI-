import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Bookmark, BookmarkCheck, Briefcase, Flag, MapPin, Search, SlidersHorizontal, Wifi } from 'lucide-react'
import api, { errorMessage } from '../services/api'
import useApi from '../hooks/useApi'
import { useToast } from '../context/ToastContext'
import { Badge, Button, Card, CardHeader, CardSkeleton, CHART_COLORS, EmptyState, ErrorState, Input, Modal, PageHeader, Pagination, ProgressBar, ScoreRing, Select, Textarea } from '../components/ui'
import { cap, scoreTone } from '../utils/format'

const MODE_TONE = { remote: 'emerald', hybrid: 'brand', onsite: 'slate' }

function JobCard({ job, match, onSave }) {
  return (
    <Card className="flex flex-col transition hover:-translate-y-0.5 hover:shadow-pop">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <Link to={`/app/jobs/${job.id}`} className="block truncate font-semibold text-navy-900 hover:text-brand-600">{job.title}</Link>
          <p className="truncate text-sm text-slate-500">{job.company}</p>
        </div>
        {match != null && <Badge tone={scoreTone(match)}>{Math.round(match)}%</Badge>}
      </div>
      <div className="mt-3 flex flex-wrap gap-1.5 text-xs">
        <Badge><MapPin className="h-3 w-3" />{job.location}</Badge><Badge tone={MODE_TONE[job.work_mode]}><Wifi className="h-3 w-3" />{cap(job.work_mode)}</Badge><Badge tone="violet">{cap(job.experience_level)}</Badge>
      </div>
      <div className="mt-3 flex flex-wrap gap-1.5">{job.skills.filter((s) => s.is_required).slice(0, 5).map((s) => <span key={s.skill_id} className="rounded-md bg-slate-100 px-2 py-0.5 text-xs text-slate-600">{s.name}</span>)}</div>
      <div className="mt-auto flex items-center justify-between pt-4">
        <Link to={`/app/jobs/${job.id}`} className="text-sm font-medium text-brand-600">View details →</Link>
        <button onClick={() => onSave(job)} aria-label={job.is_saved ? 'Unsave job' : 'Save job'} className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-brand-600">{job.is_saved ? <BookmarkCheck className="h-5 w-5 text-brand-600" /> : <Bookmark className="h-5 w-5" />}</button>
      </div>
    </Card>
  )
}

export function Jobs() {
  const toast = useToast()
  const [f, setF] = useState({ q: '', role: '', level: '', mode: '', sort: 'newest' })
  const [q, setQ] = useState('')
  const [page, setPage] = useState(1)
  useEffect(() => { const t = setTimeout(() => { setF((s) => ({ ...s, q })); setPage(1) }, 350); return () => clearTimeout(t) }, [q])
  const params = { ...Object.fromEntries(Object.entries(f).filter(([, v]) => v)), page, page_size: 12 }
  const { data, loading, error, reload, setData } = useApi('/jobs', params)
  const { data: roles } = useApi('/jobs/roles')
  const { data: matches } = useApi('/dashboard') // reuse latest matches for badges
  const scores = Object.fromEntries((matches?.latest_matches || []).map((m) => [m.job_id, m.score]))
  const set = (k) => (e) => { setF({ ...f, [k]: e.target.value }); setPage(1) }
  const toggle = async (job) => {
    try {
      if (job.is_saved) await api.delete(`/jobs/${job.id}/save`); else await api.post(`/jobs/${job.id}/save`)
      setData({ ...data, items: data.items.map((j) => (j.id === job.id ? { ...j, is_saved: !j.is_saved } : j)) })
      toast.success(job.is_saved ? 'Removed from saved jobs' : 'Saved — find it in Applications')
    } catch (e) { toast.error(errorMessage(e)) }
  }
  return (
    <div>
      <PageHeader title="Job Matching" subtitle="Browse sample job descriptions. Open any job to see an explainable match against your resume." />
      <Card className="mb-6">
        <div className="grid gap-3 md:grid-cols-5">
          <div className="relative md:col-span-2"><Search className="pointer-events-none absolute left-3 top-[38px] h-4 w-4 text-slate-400" /><Input id="q" label="Search" placeholder="Title, company or skill (e.g. FastAPI)" value={q} onChange={(e) => setQ(e.target.value)} className="pl-9" /></div>
          <Select id="role" label="Role" value={f.role} onChange={set('role')}><option value="">All roles</option>{(roles || []).map((r) => <option key={r}>{r}</option>)}</Select>
          <Select id="level" label="Experience" value={f.level} onChange={set('level')}><option value="">Any</option><option value="internship">Internship</option><option value="entry">Entry level</option><option value="mid">Mid level</option></Select>
          <Select id="mode" label="Work mode" value={f.mode} onChange={set('mode')}><option value="">Any</option><option value="remote">Remote</option><option value="hybrid">Hybrid</option><option value="onsite">On-site</option></Select>
        </div>
      </Card>
      {error ? <ErrorState message={error} onRetry={reload} /> : loading && !data ? (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">{[0, 1, 2, 3, 4, 5].map((i) => <CardSkeleton key={i} />)}</div>
      ) : !data.items.length ? <EmptyState icon={Briefcase} title="No jobs match your filters" message="Try removing a filter or searching for a different skill." action={<Button variant="secondary" onClick={() => { setQ(''); setF({ q: '', role: '', level: '', mode: '', sort: 'newest' }) }}>Clear filters</Button>} /> : (
        <>
          <p className="mb-3 text-sm text-slate-500">{data.total} job{data.total !== 1 && 's'} found</p>
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">{data.items.map((j) => <JobCard key={j.id} job={j} match={scores[j.id]} onSave={toggle} />)}</div>
          <Pagination page={data.page} pages={data.pages} onChange={setPage} />
        </>
      )}
    </div>
  )
}

const W_LABELS = { tfidf: 'Keyword (TF-IDF)', semantic: 'Semantic similarity', required: 'Required skills', optional: 'Optional skills' }

function MatchPanel({ jobId }) {
  const [res, setRes] = useState(null)
  const [err, setErr] = useState(null)
  const [loading, setLoading] = useState(true)
  const [adv, setAdv] = useState(false)
  const [w, setW] = useState({ tfidf: 15, semantic: 25, required: 45, optional: 15 })
  const run = async (weights) => {
    setLoading(true); setErr(null)
    try { const { data } = await api.post('/jobs/match', { job_id: Number(jobId), weights }); setRes(data.results[0]) }
    catch (e) { setErr({ code: e.response?.data?.error?.code, msg: errorMessage(e) }) } finally { setLoading(false) }
  }
  useEffect(() => { run(undefined) }, [jobId]) // eslint-disable-line

  if (loading && !res) return <CardSkeleton rows={5} />
  if (err?.code === 'no_resume') return <EmptyState icon={Briefcase} title="Upload a resume to see your match" message="We compare your resume text and skills with this job description." action={<Link to="/app/resumes"><Button>Upload resume</Button></Link>} />
  if (err) return <ErrorState message={err.msg} onRetry={() => run()} />
  const comps = Object.entries(res.components)
  return (
    <Card>
      <CardHeader title="Match analysis" subtitle={`${res.semantic_backend === 'sbert' ? 'Sentence-Transformer' : 'LSA'} semantic model`} action={<Button variant="ghost" size="sm" icon={SlidersHorizontal} onClick={() => setAdv(!adv)}>Weights</Button>} />
      <div className="flex flex-wrap items-center gap-6">
        <ScoreRing value={res.score} label="match" size={128} />
        <div className="min-w-56 flex-1"><Badge tone={scoreTone(res.score)} className="mb-2">{res.label}</Badge>
          <ul className="space-y-1 text-sm text-slate-600">{res.reasons.map((r) => <li key={r}>• {r}</li>)}</ul></div>
      </div>
      <div className="mt-5 h-44"><ResponsiveContainer>
        <BarChart data={comps.map(([k, c]) => ({ name: W_LABELS[k], score: Math.round((c.normalized || 0) * 100), weight: Math.round(c.weight * 100), contrib: c.contribution }))} layout="vertical" margin={{ left: 30 }}>
          <CartesianGrid horizontal={false} stroke={CHART_COLORS.grid} /><XAxis type="number" domain={[0, 100]} fontSize={11} tickLine={false} /><YAxis type="category" dataKey="name" width={130} fontSize={12} tickLine={false} axisLine={false} />
          <Tooltip formatter={(v, n, p) => [`${v}% (weight ${p.payload.weight}%, adds ${p.payload.contrib} pts)`, 'Component score']} />
          <Bar dataKey="score" radius={6}>{comps.map(([k]) => <Cell key={k} fill={k === 'required' ? CHART_COLORS.brand : k === 'optional' ? CHART_COLORS.sky : k === 'semantic' ? CHART_COLORS.violet : CHART_COLORS.navy} />)}</Bar>
        </BarChart></ResponsiveContainer></div>
      {adv && (
        <div className="mt-4 rounded-xl bg-slate-50 p-4">
          <p className="mb-3 text-xs text-slate-500">Adjust how much each component counts (normalised to 100%).</p>
          <div className="grid gap-3 sm:grid-cols-2">{Object.keys(w).map((k) => (
            <label key={k} className="text-xs text-slate-600">{W_LABELS[k]}: <b>{w[k]}</b>
              <input type="range" min="0" max="100" value={w[k]} onChange={(e) => setW({ ...w, [k]: Number(e.target.value) })} className="w-full accent-brand-600" /></label>))}</div>
          <Button size="sm" className="mt-3" disabled={!Object.values(w).some(Boolean)} onClick={() => run(Object.fromEntries(Object.entries(w).map(([k, v]) => [k, v / 100])))}>Recalculate</Button>
        </div>
      )}
      <div className="mt-5 grid gap-5 md:grid-cols-2">
        <div><h4 className="mb-2 text-sm font-semibold text-emerald-700">Matching skills ({res.matching_skills.length})</h4><div className="flex flex-wrap gap-1.5">{res.matching_skills.length ? res.matching_skills.map((s) => <Badge key={s.skill_id} tone="emerald">{s.name}</Badge>) : <span className="text-sm text-slate-400">None yet</span>}</div></div>
        <div><h4 className="mb-2 text-sm font-semibold text-red-700">Missing required ({res.missing_required.length})</h4><div className="flex flex-wrap gap-1.5">{res.missing_required.length ? res.missing_required.map((s) => <Badge key={s.skill_id} tone="red">{s.name}</Badge>) : <span className="text-sm text-slate-400">None — great!</span>}</div></div>
        {res.skills_to_improve.length > 0 && <div><h4 className="mb-2 text-sm font-semibold text-amber-700">Needs improvement</h4><div className="flex flex-wrap gap-1.5">{res.skills_to_improve.map((s) => <Badge key={s.skill_id} tone="amber">{s.name}</Badge>)}</div></div>}
        {res.missing_optional.length > 0 && <div><h4 className="mb-2 text-sm font-semibold text-slate-600">Missing optional</h4><div className="flex flex-wrap gap-1.5">{res.missing_optional.map((s) => <Badge key={s.skill_id}>{s.name}</Badge>)}</div></div>}
      </div>
      {res.recommended_skills.length > 0 && <p className="mt-4 rounded-xl bg-brand-50 p-3 text-sm text-brand-700"><b>Recommended next skills:</b> {res.recommended_skills.map((s) => s.name).join(', ')}</p>}
      <p className="mt-4 text-xs leading-relaxed text-slate-400">{res.disclaimer}</p>
    </Card>
  )
}

export function JobDetail() {
  const { id } = useParams()
  const nav = useNavigate()
  const toast = useToast()
  const { data: job, loading, error, reload, setData } = useApi(`/jobs/${id}`)
  const [track, setTrack] = useState(false)
  const [report, setReport] = useState(false)
  const [reason, setReason] = useState('')
  const [notes, setNotes] = useState('')
  if (error) return <ErrorState message={error} onRetry={reload} />
  if (loading || !job) return <CardSkeleton rows={8} />
  const save = async () => {
    try { if (job.is_saved) await api.delete(`/jobs/${job.id}/save`); else await api.post(`/jobs/${job.id}/save`); setData({ ...job, is_saved: !job.is_saved }); toast.success(job.is_saved ? 'Removed from saved' : 'Job saved') } catch (e) { toast.error(errorMessage(e)) }
  }
  const trackApp = async () => {
    try { await api.post('/applications', { company: job.company, job_title: job.title, job_id: job.id, status: 'applied', notes: notes || null }); toast.success('Application tracked'); setTrack(false); nav('/app/applications') } catch (e) { toast.error(errorMessage(e)) }
  }
  const sendReport = async () => {
    try { await api.post('/reports', { target_type: 'job', target_id: job.id, reason }); toast.success('Report sent to administrators'); setReport(false); setReason('') } catch (e) { toast.error(errorMessage(e)) }
  }
  const req = job.skills.filter((s) => s.is_required); const opt = job.skills.filter((s) => !s.is_required)
  return (
    <div>
      <PageHeader title={job.title} subtitle={`${job.company} · ${job.location} · ${cap(job.work_mode)} · ${cap(job.experience_level)} (${job.experience_min}${job.experience_max ? `–${job.experience_max}` : '+'} yrs)`}
        actions={<><Button variant="secondary" icon={job.is_saved ? BookmarkCheck : Bookmark} onClick={save}>{job.is_saved ? 'Saved' : 'Save'}</Button><Button onClick={() => setTrack(true)}>I applied — track it</Button><Link to={`/app/skill-gap?job_id=${job.id}`}><Button variant="soft">Skill gap & roadmap</Button></Link></>} />
      {job.is_sample && <p className="mb-4 rounded-xl bg-amber-50 px-4 py-2.5 text-sm text-amber-800">Sample listing: illustrative job description from a fictional company, not a real vacancy.</p>}
      <div className="grid gap-6 lg:grid-cols-5">
        <div className="space-y-6 lg:col-span-3"><MatchPanel jobId={id} /></div>
        <div className="space-y-6 lg:col-span-2">
          <Card><CardHeader title="About the role" /><p className="text-sm leading-relaxed text-slate-700">{job.description}</p>
            <h4 className="mb-1.5 mt-4 text-xs font-semibold uppercase tracking-wide text-slate-400">Responsibilities</h4><ul className="list-inside list-disc space-y-1 text-sm text-slate-700">{job.responsibilities.map((r) => <li key={r}>{r}</li>)}</ul>
            <h4 className="mb-1.5 mt-4 text-xs font-semibold uppercase tracking-wide text-slate-400">Required qualifications</h4><ul className="list-inside list-disc space-y-1 text-sm text-slate-700">{job.qualifications.map((r) => <li key={r}>{r}</li>)}</ul>
          </Card>
          <Card><CardHeader title="Skills" />
            <h4 className="mb-2 text-xs font-semibold uppercase text-slate-400">Required</h4><div className="mb-4 space-y-2">{req.map((s) => <div key={s.skill_id}><div className="flex justify-between text-sm"><span>{s.name}</span><span className="text-xs text-slate-400">importance {s.importance}/5</span></div><ProgressBar value={s.importance * 20} /></div>)}</div>
            {opt.length > 0 && <><h4 className="mb-2 text-xs font-semibold uppercase text-slate-400">Nice to have</h4><div className="flex flex-wrap gap-1.5">{opt.map((s) => <Badge key={s.skill_id}>{s.name}</Badge>)}</div></>}
          </Card>
          <button onClick={() => setReport(true)} className="flex items-center gap-1.5 text-xs text-slate-400 hover:text-red-600"><Flag className="h-3.5 w-3.5" />Report this listing</button>
        </div>
      </div>
      <Modal open={track} onClose={() => setTrack(false)} title="Track this application" footer={<><Button variant="secondary" onClick={() => setTrack(false)}>Cancel</Button><Button onClick={trackApp}>Add to tracker</Button></>}>
        <p className="mb-3 text-sm text-slate-600">{job.title} at {job.company} will be added with status <b>Applied</b>.</p><Textarea label="Notes (optional)" value={notes} onChange={(e) => setNotes(e.target.value)} />
      </Modal>
      <Modal open={report} onClose={() => setReport(false)} title="Report listing" footer={<><Button variant="secondary" onClick={() => setReport(false)}>Cancel</Button><Button disabled={reason.trim().length < 5} onClick={sendReport}>Send report</Button></>}>
        <Textarea label="What is wrong with this listing?" value={reason} onChange={(e) => setReason(e.target.value)} maxLength={500} />
      </Modal>
    </div>
  )
}
