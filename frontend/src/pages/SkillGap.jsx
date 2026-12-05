import { useEffect, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { Bar, BarChart, CartesianGrid, Legend, PolarAngleAxis, PolarGrid, PolarRadiusAxis, Radar, RadarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { CheckCircle2, Map as MapIcon, Target, TrendingUp, XCircle } from 'lucide-react'
import api, { errorMessage } from '../services/api'
import useApi from '../hooks/useApi'
import { useToast } from '../context/ToastContext'
import { Badge, Button, Card, CardHeader, CardSkeleton, CHART_COLORS, EmptyState, ErrorState, Modal, PageHeader, ProgressBar, ScoreRing, Select, Tabs } from '../components/ui'
import { LEVELS } from '../utils/format'

const PRI = { high: 'red', medium: 'amber', low: 'slate', none: 'emerald' }
const STATUS = { possessed: { label: 'Have it', tone: 'emerald', icon: CheckCircle2 }, improve: { label: 'Improve', tone: 'amber', icon: TrendingUp }, missing: { label: 'Missing', tone: 'red', icon: XCircle } }

export default function SkillGap() {
  const [sp, setSp] = useSearchParams()
  const nav = useNavigate()
  const toast = useToast()
  const { data: jobs } = useApi('/jobs', { page_size: 50 })
  const { data: roles } = useApi('/jobs/roles')
  const [mode, setMode] = useState(sp.get('job_id') ? 'job' : 'role')
  const [jobId, setJobId] = useState(sp.get('job_id') || '')
  const [role, setRole] = useState('')
  const [rep, setRep] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [tab, setTab] = useState('all')
  const [genOpen, setGenOpen] = useState(false)
  const [hours, setHours] = useState(8)
  const [busy, setBusy] = useState(false)
  const { data: profile } = useApi('/profile')

  useEffect(() => { if (profile) { setHours(profile.hours_per_week || 8); if (!role && !sp.get('job_id') && profile.target_role) setRole(profile.target_role) } }, [profile]) // eslint-disable-line

  const analyse = async () => {
    const params = mode === 'job' ? { job_id: jobId } : { role }
    if (!params.job_id && !params.role) return toast.error('Choose a target first')
    setLoading(true); setError(null)
    try { const { data } = await api.get('/skills/gaps', { params }); setRep(data); setTab('all') }
    catch (e) { setError(errorMessage(e)); setRep(null) } finally { setLoading(false) }
  }
  useEffect(() => { if (sp.get('job_id')) analyse() }, []) // eslint-disable-line

  const assess = async (skill_id, level) => {
    try { await api.post('/skills/assess', { skills: [{ skill_id, level }] }); toast.success('Skill level saved'); analyse() } catch (e) { toast.error(errorMessage(e)) }
  }
  const generate = async () => {
    setBusy(true)
    try { await api.post('/roadmaps/generate', { job_id: rep.job_id || undefined, role: rep.job_id ? undefined : rep.role, hours_per_week: Number(hours) }); toast.success('Roadmap generated'); nav('/app/roadmaps') }
    catch (e) { toast.error(errorMessage(e)) } finally { setBusy(false) }
  }
  const items = rep ? rep.items.filter((i) => tab === 'all' || i.status === tab) : []
  const S = rep?.summary

  return (
    <div>
      <PageHeader title="Skill Gap Analysis" subtitle="Compare your current skills with a job's requirements — or with the typical requirements of a whole role." />
      <Card className="mb-6">
        <div className="flex flex-wrap items-end gap-4">
          <Tabs value={mode} onChange={setMode} tabs={[{ id: 'role', label: 'By target role' }, { id: 'job', label: 'By specific job' }]} />
          <div className="min-w-64 flex-1">
            {mode === 'role' ? (
              <Select id="role" label="Target role" value={role} onChange={(e) => setRole(e.target.value)}><option value="">Select a role…</option>{(roles || []).map((r) => <option key={r}>{r}</option>)}</Select>
            ) : (
              <Select id="job" label="Job" value={jobId} onChange={(e) => { setJobId(e.target.value); setSp(e.target.value ? { job_id: e.target.value } : {}) }}><option value="">Select a job…</option>{(jobs?.items || []).map((j) => <option key={j.id} value={j.id}>{j.title} — {j.company}</option>)}</Select>
            )}
          </div>
          <Button onClick={analyse} loading={loading} icon={Target}>Analyse gap</Button>
        </div>
      </Card>

      {error && <ErrorState message={error} onRetry={analyse} />}
      {loading && !rep && <CardSkeleton rows={6} />}
      {!rep && !loading && !error && <EmptyState icon={Target} title="Choose a target to begin" message="Skill levels come from your latest resume and any self-assessments you save here." />}
      {rep && (
        <div className="space-y-6">
          <Card>
            <div className="flex flex-wrap items-center gap-6">
              <ScoreRing value={S.overall_coverage || 0} label="coverage" size={120} />
              <div className="min-w-60 flex-1">
                <h2 className="font-semibold text-navy-900">{rep.target}</h2>
                <div className="mt-3 grid grid-cols-3 gap-3 text-center">
                  {[['possessed', S.possessed], ['improve', S.improve], ['missing', S.missing]].map(([k, v]) => <div key={k} className="rounded-xl bg-slate-50 p-3"><div className="text-2xl font-bold text-navy-900">{v}</div><div className="text-xs text-slate-500">{STATUS[k].label}</div></div>)}
                </div>
                <div className="mt-3 flex gap-6 text-xs text-slate-500"><span>Required coverage: <b className="text-slate-800">{S.required_coverage ?? '—'}%</b></span><span>Optional coverage: <b className="text-slate-800">{S.optional_coverage ?? '—'}%</b></span></div>
              </div>
              <Button icon={MapIcon} onClick={() => setGenOpen(true)} disabled={!S.improve && !S.missing}>Generate roadmap</Button>
            </div>
          </Card>

          <div className="grid gap-6 lg:grid-cols-2">
            <Card><CardHeader title="Radar: required vs. current" subtitle="By skill category (level 4 = 100)" />
              <div className="h-72"><ResponsiveContainer><RadarChart data={rep.radar} outerRadius="72%"><PolarGrid /><PolarAngleAxis dataKey="category" fontSize={11} /><PolarRadiusAxis domain={[0, 100]} tick={false} axisLine={false} />
                <Radar name="Required" dataKey="required" stroke={CHART_COLORS.navy} fill={CHART_COLORS.navy} fillOpacity={0.15} /><Radar name="You" dataKey="current" stroke={CHART_COLORS.brand} fill={CHART_COLORS.brand} fillOpacity={0.4} /><Legend /><Tooltip /></RadarChart></ResponsiveContainer></div></Card>
            <Card><CardHeader title="Level by skill" subtitle="Your level vs. level required" />
              <div className="h-72"><ResponsiveContainer><BarChart data={rep.items.slice(0, 12).map((i) => ({ name: i.name, You: i.user_level, Required: i.min_level }))} layout="vertical" margin={{ left: 40 }}>
                <CartesianGrid horizontal={false} stroke={CHART_COLORS.grid} /><XAxis type="number" domain={[0, 4]} ticks={[0, 1, 2, 3, 4]} fontSize={11} /><YAxis type="category" dataKey="name" width={110} fontSize={11} tickLine={false} axisLine={false} /><Tooltip /><Legend />
                <Bar dataKey="Required" fill={CHART_COLORS.navy} radius={4} barSize={8} /><Bar dataKey="You" fill={CHART_COLORS.brand} radius={4} barSize={8} /></BarChart></ResponsiveContainer></div></Card>
          </div>

          <div>
            <Tabs value={tab} onChange={setTab} tabs={[{ id: 'all', label: 'All', count: S.total }, { id: 'missing', label: 'Missing', count: S.missing }, { id: 'improve', label: 'Needs improvement', count: S.improve }, { id: 'possessed', label: 'Have', count: S.possessed }]} />
            <div className="mt-4 grid gap-4 md:grid-cols-2 xl:grid-cols-3">
              {items.map((i) => { const st = STATUS[i.status]; const Icon = st.icon; return (
                <Card key={i.skill_id}>
                  <div className="flex items-start justify-between gap-2"><div><h3 className="font-semibold text-navy-900">{i.name}</h3><p className="text-xs text-slate-500">{i.category} · {i.is_required ? 'Required' : 'Optional'} · importance {i.importance}/5</p></div><Badge tone={st.tone}><Icon className="h-3 w-3" />{st.label}</Badge></div>
                  <div className="mt-3"><div className="mb-1 flex justify-between text-xs text-slate-500"><span>You: {LEVELS[i.user_level]}</span><span>Need: {LEVELS[i.min_level]}</span></div><ProgressBar value={(i.user_level / 4) * 100} tone={i.status === 'possessed' ? 'emerald' : i.status === 'improve' ? 'amber' : 'red'} label={`${i.name} level`} /></div>
                  <div className="mt-3 flex items-center justify-between gap-2">
                    {i.priority !== 'none' ? <Badge tone={PRI[i.priority]}>{i.priority} priority</Badge> : <span />}
                    <select aria-label={`Set your level for ${i.name}`} value={i.user_level} onChange={(e) => assess(i.skill_id, Number(e.target.value))} className="rounded-lg border border-slate-200 bg-white px-2 py-1 text-xs text-slate-600">
                      {LEVELS.map((l, n) => <option key={l} value={n}>{n === 0 ? 'I don’t have it' : `I am ${l.toLowerCase()}`}</option>)}</select>
                  </div>
                </Card>) })}
            </div>
            <p className="mt-4 text-xs text-slate-400">Levels: 1 beginner · 2 working · 3 proficient · 4 expert. Resume-based levels are estimates from evidence in your resume; use the selector to correct them honestly.</p>
          </div>
        </div>
      )}
      <Modal open={genOpen} onClose={() => setGenOpen(false)} title="Generate learning roadmap" footer={<><Button variant="secondary" onClick={() => setGenOpen(false)}>Cancel</Button><Button loading={busy} onClick={generate}>Generate</Button></>}>
        <p className="mb-4 text-sm text-slate-600">We'll plan {S && S.missing + S.improve} skills for <b>{rep?.target}</b>. Your current active roadmap (if any) is archived; completed tasks carry over.</p>
        <label className="text-sm font-medium text-slate-700">Study hours per week: <b>{hours}</b><input type="range" min="2" max="40" value={hours} onChange={(e) => setHours(e.target.value)} className="mt-2 w-full accent-brand-600" /></label>
      </Modal>
    </div>
  )
}
