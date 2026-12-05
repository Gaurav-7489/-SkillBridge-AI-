import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { BookOpen, CheckCircle2, Circle, ExternalLink, FolderGit2, Map as MapIcon, Pencil, Repeat, ShieldCheck } from 'lucide-react'
import api, { errorMessage } from '../services/api'
import useApi from '../hooks/useApi'
import { useToast } from '../context/ToastContext'
import { Badge, Button, Card, CardHeader, CardSkeleton, EmptyState, ErrorState, PageHeader, ProgressBar, ScoreRing, Tabs, cx } from '../components/ui'
import { cap, fmtDate } from '../utils/format'

const TYPE = { study: { icon: BookOpen, label: 'Study', tone: 'brand' }, resource: { icon: ExternalLink, label: 'Resource', tone: 'violet' }, practice: { icon: Pencil, label: 'Practice', tone: 'amber' }, project: { icon: FolderGit2, label: 'Mini-project', tone: 'emerald' } }

export default function Roadmaps() {
  const { data: list, loading, error, reload } = useApi('/roadmaps')
  const [sel, setSel] = useState(null)
  const active = list?.find((r) => r.status === 'active')
  const id = sel || active?.id
  const { data: rm, loading: l2, reload: r2, setData } = useApi(id ? `/roadmaps/${id}` : null)
  const [stage, setStage] = useState('all')
  const [pending, setPending] = useState(null)
  const toast = useToast()

  const weeks = useMemo(() => {
    if (!rm) return []
    const m = new Map()
    rm.tasks.filter((t) => stage === 'all' || t.stage === stage).forEach((t) => { if (!m.has(t.week)) m.set(t.week, []); m.get(t.week).push(t) })
    return [...m.entries()].sort((a, b) => a[0] - b[0])
  }, [rm, stage])

  const toggle = async (t) => {
    setPending(t.id)
    try { const { data } = await api.put(`/roadmaps/${rm.id}/tasks/${t.id}`, { is_completed: !t.is_completed }); setData(data); reload() }
    catch (e) { toast.error(errorMessage(e)) } finally { setPending(null) }
  }
  const regenerate = async () => {
    try { const { data } = await api.post('/roadmaps/generate', { job_id: rm.job_id || undefined, role: rm.job_id ? undefined : rm.target_role.replace(/ \(aggregated.*\)$/, ''), hours_per_week: rm.hours_per_week }); toast.success('Roadmap regenerated from your current skills'); setSel(data.id); reload() }
    catch (e) { toast.error(errorMessage(e)) }
  }

  if (error) return <ErrorState message={error} onRetry={reload} />
  if (loading) return <CardSkeleton rows={6} />
  if (!list.length) return (<div><PageHeader title="Learning Roadmap" /><EmptyState icon={MapIcon} title="No roadmap yet" message="Pick a target role or job on the Skill Gap page and generate a personalised plan." action={<Link to="/app/skill-gap"><Button>Open Skill Gap</Button></Link>} /></div>)

  const P = rm?.progress
  const stageCounts = (s) => rm?.tasks.filter((t) => t.stage === s).length
  return (
    <div>
      <PageHeader title="Learning Roadmap" subtitle="Tasks are ordered by prerequisites and your study hours. Resources come from a curated catalogue." actions={<><Button variant="secondary" icon={Repeat} onClick={regenerate} disabled={!rm}>Regenerate</Button><Link to="/app/skill-gap"><Button>New target</Button></Link></>} />
      {list.length > 1 && <div className="mb-4 flex flex-wrap gap-2">{list.map((r) => <button key={r.id} onClick={() => setSel(r.id)} className={cx('rounded-full border px-3 py-1 text-xs', (id === r.id) ? 'border-brand-500 bg-brand-50 text-brand-700' : 'border-slate-200 bg-white text-slate-600')}>{r.target_role.slice(0, 40)} · {fmtDate(r.created_at)} {r.status === 'archived' && '(archived)'}</button>)}</div>}
      {l2 || !rm ? <CardSkeleton rows={6} /> : (
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="space-y-6 lg:col-span-1">
            <Card>
              <div className="flex items-center gap-4"><ScoreRing value={P.percent} label="done" size={96} /><div><h2 className="font-semibold text-navy-900">{rm.target_role}</h2><p className="text-xs text-slate-500">{rm.total_weeks} weeks · {rm.total_hours} h · {rm.hours_per_week} h/week</p></div></div>
              <div className="mt-4 grid grid-cols-2 gap-3 text-center text-xs text-slate-500"><div className="rounded-xl bg-slate-50 p-3"><b className="block text-lg text-navy-900">{P.completed_tasks}/{P.total_tasks}</b>tasks done</div><div className="rounded-xl bg-slate-50 p-3"><b className="block text-lg text-navy-900">{P.skills_completed}/{P.skills_total}</b>skills completed</div></div>
              <p className="mt-3 text-xs text-slate-400">Finish every task of a skill and it is added to your profile as “learned via roadmap”.</p>
            </Card>
            <Card><CardHeader title="Stages" />
              <div className="space-y-2">{['all', 'beginner', 'intermediate', 'advanced'].map((s) => <button key={s} onClick={() => setStage(s)} className={cx('flex w-full items-center justify-between rounded-xl px-3 py-2 text-sm', stage === s ? 'bg-brand-50 font-medium text-brand-700' : 'text-slate-600 hover:bg-slate-50')}>{cap(s)}<span className="text-xs text-slate-400">{s === 'all' ? rm.tasks.length : stageCounts(s)}</span></button>)}</div>
            </Card>
          </div>
          <div className="space-y-5 lg:col-span-2">
            {weeks.map(([w, tasks]) => (
              <Card key={w}>
                <div className="mb-3 flex items-center justify-between"><h3 className="font-semibold text-navy-900">Week {w}</h3><span className="text-xs text-slate-400">{tasks.reduce((a, t) => a + t.est_hours, 0).toFixed(1)} h · {tasks.filter((t) => t.is_completed).length}/{tasks.length} done</span></div>
                <ul className="divide-y divide-slate-100">{tasks.map((t) => { const T = TYPE[t.task_type]; return (
                  <li key={t.id} className="flex items-start gap-3 py-3">
                    <button onClick={() => toggle(t)} disabled={pending === t.id} role="checkbox" aria-checked={t.is_completed} aria-label={`Mark "${t.title}" ${t.is_completed ? 'incomplete' : 'complete'}`} className="mt-0.5 shrink-0">{t.is_completed ? <CheckCircle2 className="h-6 w-6 text-emerald-500" /> : <Circle className="h-6 w-6 text-slate-300 hover:text-brand-500" />}</button>
                    <div className="min-w-0 flex-1">
                      <p className={cx('text-sm font-medium', t.is_completed ? 'text-slate-400 line-through' : 'text-navy-900')}>{t.title}</p>
                      <div className="mt-1 flex flex-wrap items-center gap-2 text-xs"><Badge tone={T.tone}><T.icon className="h-3 w-3" />{T.label}</Badge><Badge>{cap(t.stage)}</Badge><span className="text-slate-400">{t.est_hours} h</span></div>
                      {t.resource ? (<a href={t.resource.url} target="_blank" rel="noopener noreferrer" className="mt-1.5 inline-flex items-center gap-1 text-xs font-medium text-brand-600 hover:underline"><ExternalLink className="h-3 w-3" />Open {t.resource.provider}{t.resource.is_verified && <ShieldCheck className="h-3 w-3 text-emerald-500" title={`Link verified ${t.resource.verified_on}`} />}</a>) : t.description && <p className="mt-1 text-xs text-slate-500">{t.description}</p>}
                    </div>
                  </li>) })}</ul>
              </Card>))}
          </div>
        </div>
      )}
    </div>
  )
}
