import { Link } from 'react-router-dom'
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { ArrowRight, Briefcase, ClipboardList, FileText, MessageSquare, Sparkles, Target, Upload } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import useApi from '../hooks/useApi'
import { Badge, Button, Card, CardHeader, CardSkeleton, CHART_COLORS, EmptyState, ErrorState, ProgressBar, ScoreRing, StatCard } from '../components/ui'
import { fmtDate, scoreTone, timeAgo } from '../utils/format'

const COMP_LABEL = { skill_coverage: 'Skills', learning_progress: 'Learning', interview_performance: 'Interviews', project_completion: 'Projects', resume_completeness: 'Resume' }

export default function Dashboard() {
  const { user } = useAuth()
  const { data: d, loading, error, reload } = useApi('/dashboard')
  const hour = new Date().getHours()
  const greet = hour < 12 ? 'Good morning' : hour < 18 ? 'Good afternoon' : 'Good evening'

  if (error) return <ErrorState message={error} onRetry={reload} />
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div><h1 className="text-2xl font-bold tracking-tight text-navy-900">{greet}, {user?.full_name?.split(' ')[0]} 👋</h1><p className="text-sm text-slate-500">Here is where your career preparation stands today.</p></div>
        <Link to="/app/resumes"><Button icon={Upload}>{d?.resume ? 'Upload new resume' : 'Upload resume'}</Button></Link>
      </div>

      {loading || !d ? (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">{[0, 1, 2, 3].map((i) => <CardSkeleton key={i} rows={2} />)}</div>
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard icon={Sparkles} label="Skills detected" value={d.totals.skills} hint={d.resume ? `from ${d.resume.filename}` : 'upload a resume'} />
            <StatCard icon={FileText} label="Resume completeness" value={d.resume ? `${Math.round(d.resume.completeness)}%` : '—'} tone="violet" />
            <StatCard icon={MessageSquare} label="Interviews done" value={d.totals.interviews} tone="amber" hint={d.interviews.length ? `last: ${d.interviews.at(-1).score}/100` : 'none yet'} />
            <StatCard icon={ClipboardList} label="Applications" value={d.totals.applications} tone="emerald" hint={`${d.applications.interview} interviewing`} />
          </div>

          <div className="grid gap-6 lg:grid-cols-3">
            <Card className="lg:col-span-1">
              <CardHeader title="Career readiness" subtitle="Separate from job-match scores" icon={Target} action={<Link to="/app/analytics" className="text-sm font-medium text-brand-600">Details</Link>} />
              <div className="flex items-center gap-5">
                <ScoreRing value={d.readiness.overall} label="/ 100" />
                <div className="flex-1 space-y-2.5">
                  <Badge tone="brand">{d.readiness.band}</Badge>
                  {Object.entries(d.readiness.components).map(([k, v]) => (
                    <div key={k}><div className="mb-1 flex justify-between text-xs text-slate-500"><span>{COMP_LABEL[k]}</span><span>{Math.round(v)}</span></div><ProgressBar value={v} tone={scoreTone(v)} /></div>
                  ))}
                </div>
              </div>
            </Card>

            <Card className="lg:col-span-2">
              <CardHeader title="Latest job matches" subtitle="Resume ↔ job description alignment" icon={Briefcase} action={<Link to="/app/jobs" className="text-sm font-medium text-brand-600">Browse jobs</Link>} />
              {d.latest_matches.length ? (
                <ul className="divide-y divide-slate-100">
                  {d.latest_matches.map((m) => (
                    <li key={m.job_id}><Link to={`/app/jobs/${m.job_id}`} className="flex items-center gap-4 py-3 hover:bg-slate-50/70">
                      <div className="min-w-0 flex-1"><p className="truncate font-medium text-navy-900">{m.title}</p><p className="truncate text-xs text-slate-500">{m.company}</p></div>
                      <Badge tone={scoreTone(m.score)}>{m.label}</Badge>
                      <span className="w-12 text-right text-lg font-bold text-navy-900">{Math.round(m.score)}%</span>
                    </Link></li>
                  ))}
                </ul>
              ) : <EmptyState icon={Briefcase} title="No matches yet" message="Upload a resume and we'll compare it with every job in the database." action={<Link to="/app/resumes"><Button size="sm">Upload resume</Button></Link>} />}
            </Card>

            <Card>
              <CardHeader title="Recommended roles" subtitle="Average of your top matches per role" />
              {d.recommended_roles.length ? (
                <ul className="space-y-3">{d.recommended_roles.map((r) => (
                  <li key={r.role}><div className="mb-1 flex justify-between text-sm"><span className="font-medium text-slate-700">{r.role}</span><span className="text-slate-500">{r.avg_score}%</span></div><ProgressBar value={r.avg_score} tone={scoreTone(r.avg_score)} /></li>
                ))}</ul>
              ) : <p className="text-sm text-slate-500">Available after your first resume analysis.</p>}
            </Card>

            <Card>
              <CardHeader title="Top missing skills" subtitle="Across your best-matching jobs" action={<Link to="/app/skill-gap" className="text-sm font-medium text-brand-600">Skill gap</Link>} />
              {d.missing_skills.length ? (
                <div className="flex flex-wrap gap-2">{d.missing_skills.map((s) => <Badge key={s.name} tone="amber">{s.name} · {s.jobs} job{s.jobs > 1 ? 's' : ''}</Badge>)}</div>
              ) : <p className="text-sm text-slate-500">No gaps to show yet.</p>}
            </Card>

            <Card>
              <CardHeader title="Roadmap progress" action={<Link to="/app/roadmaps" className="text-sm font-medium text-brand-600">Open</Link>} />
              {d.roadmap ? (
                <div><p className="mb-1 truncate text-sm font-medium text-slate-700">{d.roadmap.target_role}</p>
                  <ProgressBar value={d.roadmap.progress.percent} tone="emerald" label="Roadmap progress" />
                  <p className="mt-2 text-xs text-slate-500">{d.roadmap.progress.completed_tasks}/{d.roadmap.progress.total_tasks} tasks · {d.roadmap.progress.skills_completed}/{d.roadmap.progress.skills_total} skills completed</p></div>
              ) : <EmptyState icon={Target} title="No roadmap yet" message="Generate one from the Skill Gap page." action={<Link to="/app/skill-gap"><Button size="sm" variant="soft">Create roadmap</Button></Link>} />}
            </Card>

            <Card className="lg:col-span-2">
              <CardHeader title="Mock interview performance" action={<Link to="/app/interviews" className="text-sm font-medium text-brand-600">Practise</Link>} />
              {d.interviews.length ? (
                <div className="h-48"><ResponsiveContainer><AreaChart data={d.interviews.map((i, n) => ({ n: `#${n + 1}`, score: i.score, role: i.job_role }))}>
                  <defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor={CHART_COLORS.brand} stopOpacity={0.3} /><stop offset="100%" stopColor={CHART_COLORS.brand} stopOpacity={0} /></linearGradient></defs>
                  <CartesianGrid stroke={CHART_COLORS.grid} vertical={false} /><XAxis dataKey="n" tickLine={false} axisLine={false} fontSize={12} /><YAxis domain={[0, 100]} tickLine={false} axisLine={false} fontSize={12} width={30} />
                  <Tooltip /><Area type="monotone" dataKey="score" stroke={CHART_COLORS.brand} strokeWidth={2.5} fill="url(#g)" />
                </AreaChart></ResponsiveContainer></div>
              ) : <EmptyState icon={MessageSquare} title="No interviews completed" message="Complete a mock interview to see your score trend." action={<Link to="/app/interviews"><Button size="sm" variant="soft">Start interview</Button></Link>} />}
            </Card>

            <Card className="lg:col-span-3">
              <CardHeader title="Recent activity" />
              {d.recent_activity.length ? (
                <ul className="grid gap-x-8 sm:grid-cols-2">{d.recent_activity.map((a, i) => (
                  <li key={i} className="flex items-center justify-between gap-3 border-b border-slate-100 py-2.5 text-sm"><span className="truncate text-slate-700">{a.text}</span><span className="shrink-0 text-xs text-slate-400">{timeAgo(a.at)}</span></li>
                ))}</ul>
              ) : <p className="text-sm text-slate-500">Your activity will appear here.</p>}
            </Card>
          </div>
        </>
      )}
    </div>
  )
}
