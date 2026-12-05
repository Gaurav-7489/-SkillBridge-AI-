import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { ArrowRight, Info } from 'lucide-react'
import { Link } from 'react-router-dom'
import useApi from '../hooks/useApi'
import { Badge, Card, CardHeader, CardSkeleton, ErrorState, PageHeader, ProgressBar, ScoreRing, CHART_COLORS } from '../components/ui'
import { scoreTone } from '../utils/format'

const LINK = { skill_coverage: '/app/skill-gap', learning_progress: '/app/roadmaps', interview_performance: '/app/interviews', project_completion: '/app/roadmaps', resume_completeness: '/app/resumes' }

export default function Analytics() {
  const { data, loading, error, reload } = useApi('/analytics/readiness')
  if (loading) return <div><PageHeader title="Career Readiness" /><CardSkeleton rows={6} /></div>
  if (error) return <ErrorState message={error} onRetry={reload} />
  const comps = Object.entries(data.components)
  return (
    <div>
      <PageHeader title="Career Readiness" subtitle="A progress indicator built from your own activity — not a prediction of hiring outcomes." />
      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="flex flex-col items-center justify-center text-center"><ScoreRing value={data.overall} size={160} label="overall" /><Badge tone={scoreTone(data.overall)} className="mt-3">{data.band}</Badge></Card>
        <Card className="lg:col-span-2"><CardHeader title="Components" subtitle="Weighted contributions to your overall score" />
          <div className="space-y-4">{comps.map(([k, c]) => (
            <div key={k}><div className="mb-1 flex items-center justify-between text-sm"><Link to={LINK[k]} className="font-medium text-navy-900 hover:text-brand-600">{c.label} <span className="text-xs font-normal text-slate-400">· weight {Math.round(c.weight * 100)}%</span></Link><span className="font-semibold text-navy-900">{Math.round(c.score)}</span></div>
              <ProgressBar value={c.score} tone={scoreTone(c.score)} label={c.label} /><p className="mt-1 text-xs text-slate-500">{c.detail}{!c.has_data && ' · no data yet'}</p></div>))}</div>
        </Card>
      </div>
      <div className="mt-6 grid gap-6 lg:grid-cols-3">
        <Card><CardHeader title="Strengths" />{data.strengths.length ? <ul className="space-y-1.5 text-sm text-slate-700">{data.strengths.map((s) => <li key={s} className="flex gap-2"><span className="text-emerald-500">●</span>{s}</li>)}</ul> : <p className="text-sm text-slate-500">No area has reached 70 yet — keep going.</p>}</Card>
        <Card><CardHeader title="Areas to improve" />{data.areas_for_improvement.length ? <ul className="space-y-1.5 text-sm text-slate-700">{data.areas_for_improvement.map((s) => <li key={s} className="flex gap-2"><span className="text-amber-500">●</span>{s}</li>)}</ul> : <p className="text-sm text-slate-500">Nothing below 50. Nice.</p>}</Card>
        <Card><CardHeader title="Next steps" />{data.next_steps.length ? <ul className="space-y-2 text-sm text-slate-700">{data.next_steps.map((s) => <li key={s} className="flex gap-2"><ArrowRight className="mt-0.5 h-4 w-4 shrink-0 text-brand-600" />{s}</li>)}</ul> : <p className="text-sm text-slate-500">You're on track.</p>}</Card>
      </div>
      <Card className="mt-6"><CardHeader title="Progress over time" subtitle="One snapshot is saved each day you open this page" />
        {data.history.length < 2 ? <p className="text-sm text-slate-500">Come back on another day to see your trend — only {data.history.length} snapshot{data.history.length === 1 ? '' : 's'} so far.</p> : (
          <div className="h-64"><ResponsiveContainer><LineChart data={data.history}><CartesianGrid vertical={false} stroke={CHART_COLORS.grid} /><XAxis dataKey="day" fontSize={12} tickLine={false} /><YAxis domain={[0, 100]} width={30} fontSize={12} tickLine={false} axisLine={false} /><Tooltip /><Legend />
            <Line type="monotone" dataKey="overall" name="Overall" stroke={CHART_COLORS.brand} strokeWidth={2.5} dot={false} /><Line type="monotone" dataKey="skill_coverage" name="Skills" stroke={CHART_COLORS.green} dot={false} /><Line type="monotone" dataKey="interview_performance" name="Interviews" stroke={CHART_COLORS.amber} dot={false} /></LineChart></ResponsiveContainer></div>)}
      </Card>
      <p className="mt-4 flex items-start gap-2 text-xs text-slate-500"><Info className="mt-0.5 h-3.5 w-3.5 shrink-0" />{data.note}</p>
    </div>
  )
}
