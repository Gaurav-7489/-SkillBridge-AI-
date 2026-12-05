import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { PolarAngleAxis, PolarGrid, PolarRadiusAxis, Radar, RadarChart, ResponsiveContainer } from 'recharts'
import { CheckCircle2, ChevronRight, MessageSquare, Play, Send, Lightbulb, AlertCircle } from 'lucide-react'
import api, { errorMessage } from '../services/api'
import useApi from '../hooks/useApi'
import { useToast } from '../context/ToastContext'
import { Badge, Button, Card, CardHeader, CardSkeleton, ConfirmDialog, EmptyState, ErrorState, PageHeader, ProgressBar, ScoreRing, Select, Textarea, cx } from '../components/ui'
import { cap, fmtDate, scoreTone } from '../utils/format'

const CAT_TONE = { technical: 'brand', hr: 'violet', behavioural: 'emerald', situational: 'amber' }
const RUBRIC = { relevance: 'Relevance', technical_correctness: 'Technical correctness', completeness: 'Completeness', clarity: 'Clarity', problem_solving: 'Problem-solving' }

export function Interviews() {
  const nav = useNavigate()
  const toast = useToast()
  const { data: roles } = useApi('/jobs/roles')
  const { data: profile } = useApi('/profile')
  const { data: hist, loading, error, reload } = useApi('/interviews/history')
  const [f, setF] = useState({ job_role: '', difficulty: 'medium', num_questions: 8 })
  const [busy, setBusy] = useState(false)
  const role = f.job_role || profile?.target_role || ''
  const start = async () => {
    if (!role) return toast.error('Select a job role')
    setBusy(true)
    try { const { data } = await api.post('/interviews/start', { ...f, job_role: role, num_questions: Number(f.num_questions) }); nav(`/app/interviews/${data.id}`) }
    catch (e) { toast.error(errorMessage(e)) } finally { setBusy(false) }
  }
  return (
    <div>
      <PageHeader title="Mock Interviews" subtitle="Practise with written answers. Each answer is scored on a transparent five-criteria rubric." />
      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-1">
          <CardHeader title="Start a new interview" icon={Play} />
          <div className="space-y-4">
            <Select id="role" label="Job role" value={role} onChange={(e) => setF({ ...f, job_role: e.target.value })}><option value="">Select a role…</option>{(roles || []).map((r) => <option key={r}>{r}</option>)}</Select>
            <Select id="diff" label="Difficulty" value={f.difficulty} onChange={(e) => setF({ ...f, difficulty: e.target.value })}><option value="easy">Easy</option><option value="medium">Medium</option><option value="hard">Hard</option></Select>
            <Select id="num" label="Number of questions" value={f.num_questions} onChange={(e) => setF({ ...f, num_questions: e.target.value })}>{[5, 6, 8, 10, 12].map((n) => <option key={n}>{n}</option>)}</Select>
            <Button className="w-full" loading={busy} onClick={start} icon={Play}>Start interview</Button>
            <p className="text-xs leading-relaxed text-slate-400">Mix of technical, HR, behavioural and situational questions. Automated practice feedback — not a human interview or a validated hiring assessment.</p>
          </div>
        </Card>
        <div className="lg:col-span-2">
          <h2 className="mb-3 font-semibold text-navy-900">History</h2>
          {error ? <ErrorState message={error} onRetry={reload} /> : loading ? <CardSkeleton /> : !hist.length ? <EmptyState icon={MessageSquare} title="No interviews yet" message="Your completed interviews and scores will appear here." /> : (
            <div className="space-y-3">{hist.map((h) => (
              <Link key={h.id} to={`/app/interviews/${h.id}`}><Card className="flex items-center gap-4 transition hover:border-brand-300">
                <div className="min-w-0 flex-1"><p className="font-semibold text-navy-900">{h.job_role}</p><p className="text-xs text-slate-500">{cap(h.difficulty)} · {h.answered}/{h.total_questions} answered · {fmtDate(h.started_at)}</p></div>
                {h.status === 'completed' ? <Badge tone={scoreTone(h.overall_score)}>{h.overall_score}/100</Badge> : <Badge tone="amber">In progress</Badge>}<ChevronRight className="h-4 w-4 text-slate-300" />
              </Card></Link>))}</div>
          )}
        </div>
      </div>
    </div>
  )
}

function Rubric({ rubric }) {
  return <div className="grid gap-2 sm:grid-cols-5">{Object.entries(RUBRIC).map(([k, l]) => <div key={k} className="rounded-xl bg-slate-50 p-2.5 text-center"><div className="text-lg font-bold text-navy-900">{rubric?.[k] ?? 0}<span className="text-xs font-normal text-slate-400">/10</span></div><div className="text-[11px] leading-tight text-slate-500">{l}</div></div>)}</div>
}

function Report({ iv }) {
  const r = iv.result
  const radar = Object.entries(RUBRIC).map(([k, l]) => ({ criterion: l, score: r.rubric_averages[k] }))
  return (
    <div className="space-y-6">
      <Card>
        <div className="flex flex-wrap items-center gap-6"><ScoreRing value={r.overall_score} label="overall" size={130} />
          <div className="min-w-60 flex-1"><Badge tone={scoreTone(r.overall_score)} className="mb-2">{r.performance_label}</Badge><h2 className="text-xl font-bold text-navy-900">{iv.job_role} interview</h2><p className="text-sm text-slate-500">{cap(iv.difficulty)} · {r.answered}/{r.total_questions} answered</p>
            <div className="mt-3 flex flex-wrap gap-2">{Object.entries(r.category_scores).map(([c, s]) => <Badge key={c} tone={CAT_TONE[c]}>{cap(c)}: {s}</Badge>)}</div></div></div>
        {r.coach_note && <p className="mt-4 rounded-xl bg-brand-50 p-3 text-sm text-brand-800">{r.coach_note}</p>}
      </Card>
      <div className="grid gap-6 md:grid-cols-2">
        <Card><CardHeader title="Rubric averages" /><div className="h-60"><ResponsiveContainer><RadarChart data={radar} outerRadius="70%"><PolarGrid /><PolarAngleAxis dataKey="criterion" fontSize={11} /><PolarRadiusAxis domain={[0, 10]} tick={false} axisLine={false} /><Radar dataKey="score" stroke="#2563eb" fill="#2563eb" fillOpacity={0.35} /></RadarChart></ResponsiveContainer></div></Card>
        <Card className="space-y-4">
          <div><h3 className="mb-2 flex items-center gap-2 font-semibold text-emerald-700"><CheckCircle2 className="h-4 w-4" />Strengths</h3>{r.strengths.length ? <ul className="space-y-1 text-sm text-slate-700">{r.strengths.map((s) => <li key={s}>• {s}</li>)}</ul> : <p className="text-sm text-slate-400">Keep practising — strengths show up at 7/10+.</p>}</div>
          <div><h3 className="mb-2 flex items-center gap-2 font-semibold text-amber-700"><AlertCircle className="h-4 w-4" />Weaknesses</h3>{r.weaknesses.length ? <ul className="space-y-1 text-sm text-slate-700">{r.weaknesses.map((s) => <li key={s}>• {s}</li>)}</ul> : <p className="text-sm text-slate-400">None flagged.</p>}</div>
        </Card>
      </div>
      <Card><CardHeader title="Suggested improvements & topics to prepare" icon={Lightbulb} />
        <ul className="list-inside list-disc space-y-1 text-sm text-slate-700">{r.suggestions.map((s) => <li key={s}>{s}</li>)}</ul>
        {r.recommended_topics.length > 0 && <div className="mt-4"><p className="mb-2 text-xs font-semibold uppercase text-slate-400">Concepts to revise</p><div className="flex flex-wrap gap-2">{r.recommended_topics.map((t) => <Badge key={t} tone="amber">{t}</Badge>)}</div></div>}
      </Card>
      <div><h3 className="mb-3 font-semibold text-navy-900">Question-by-question feedback</h3><div className="space-y-4">{iv.questions.map((q) => (
        <Card key={q.question_id}>
          <div className="flex items-start justify-between gap-3"><div><Badge tone={CAT_TONE[q.category]}>{cap(q.category)}</Badge><p className="mt-2 font-medium text-navy-900">{q.position}. {q.question}</p></div><Badge tone={q.answered ? scoreTone(q.score) : 'slate'}>{q.answered ? `${Math.round(q.score)}/100` : 'Skipped'}</Badge></div>
          {q.answered && <><p className="mt-3 whitespace-pre-wrap rounded-xl bg-slate-50 p-3 text-sm text-slate-700">{q.answer_text}</p><div className="mt-3"><Rubric rubric={q.rubric} /></div>
            <div className="mt-3 grid gap-3 text-sm md:grid-cols-2">{q.feedback?.strengths?.length > 0 && <ul className="space-y-1 text-emerald-800">{q.feedback.strengths.map((s) => <li key={s}>✓ {s}</li>)}</ul>}{q.feedback?.improvements?.length > 0 && <ul className="space-y-1 text-amber-800">{q.feedback.improvements.map((s) => <li key={s}>→ {s}</li>)}</ul>}</div></>}
          {q.reference_answer && <details className="mt-3 text-sm"><summary className="cursor-pointer font-medium text-brand-600">Show reference answer outline</summary><p className="mt-2 rounded-xl bg-brand-50 p-3 text-slate-700">{q.reference_answer}</p></details>}
        </Card>))}</div></div>
      <p className="text-xs text-slate-400">{r.disclaimer}</p>
    </div>
  )
}

export function InterviewSession() {
  const { id } = useParams()
  const toast = useToast()
  const { data: iv, loading, error, reload, setData } = useApi(`/interviews/${id}`)
  const [idx, setIdx] = useState(null)
  const [text, setText] = useState(null)
  const [busy, setBusy] = useState(false)
  const [confirm, setConfirm] = useState(false)
  const [last, setLast] = useState(null)
  if (error) return <ErrorState message={error} onRetry={reload} />
  if (loading || !iv) return <CardSkeleton rows={6} />
  if (iv.status === 'completed') return <div><PageHeader title="Interview report" actions={<Link to="/app/interviews"><Button variant="secondary">All interviews</Button></Link>} /><Report iv={iv} /></div>

  const i = idx ?? Math.max(0, iv.questions.findIndex((q) => !q.answered))
  const q = iv.questions[i]
  const cur = text ?? (q.answer_text || '')
  const words = cur.trim() ? cur.trim().split(/\s+/).length : 0

  const submit = async () => {
    if (cur.trim().length < 3) return toast.error('Write an answer first')
    setBusy(true)
    try {
      const { data } = await api.post(`/interviews/${id}/answers`, { question_id: q.question_id, answer_text: cur })
      setData({ ...iv, questions: iv.questions.map((x) => (x.question_id === q.question_id ? { ...x, ...data } : x)), answered: iv.questions.filter((x) => x.answered || x.question_id === q.question_id).length })
      setLast({ q: q.question_id, ...data })
    } catch (e) { toast.error(errorMessage(e)) } finally { setBusy(false) }
  }
  const go = (n) => { setIdx(n); setText(null); setLast(null) }
  const finish = async () => {
    setBusy(true)
    try { const { data } = await api.post(`/interviews/${id}/evaluate`); setData(data); setConfirm(false); window.scrollTo(0, 0) }
    catch (e) { toast.error(errorMessage(e)); setConfirm(false) } finally { setBusy(false) }
  }
  const answeredCount = iv.questions.filter((x) => x.answered).length
  const fb = last?.q === q.question_id ? last : q.answered ? q : null

  return (
    <div className="mx-auto max-w-3xl">
      <PageHeader title={`${iv.job_role} interview`} subtitle={`${cap(iv.difficulty)} · ${answeredCount}/${iv.total_questions} answered`} actions={<Button variant="navy" onClick={() => setConfirm(true)} disabled={!answeredCount}>Finish & get report</Button>} />
      <ProgressBar value={(answeredCount / iv.total_questions) * 100} className="mb-4" label="Interview progress" />
      <div className="mb-4 flex flex-wrap gap-1.5">{iv.questions.map((x, n) => <button key={x.question_id} onClick={() => go(n)} aria-label={`Question ${n + 1}`} className={cx('h-8 w-8 rounded-lg text-xs font-semibold', n === i ? 'bg-navy-900 text-white' : x.answered ? 'bg-emerald-100 text-emerald-700' : 'bg-white text-slate-500 ring-1 ring-slate-200')}>{n + 1}</button>)}</div>
      <Card>
        <div className="mb-3 flex items-center gap-2"><Badge tone={CAT_TONE[q.category]}>{cap(q.category)}</Badge><Badge>{cap(q.difficulty)}</Badge><span className="text-xs text-slate-400">Question {i + 1} of {iv.total_questions}</span></div>
        <h2 className="text-lg font-semibold leading-snug text-navy-900">{q.question}</h2>
        <div className="mt-4"><Textarea id="answer" label="Your answer" value={cur} onChange={(e) => setText(e.target.value)} rows={8} maxLength={5000} placeholder="Type your answer as you would say it in an interview. Use examples and explain your reasoning." className="min-h-44" />
          <div className="mt-1 flex justify-between text-xs text-slate-400"><span>{words} words</span><span>{q.category === 'behavioural' ? 'Tip: use Situation → Task → Action → Result' : 'Tip: define, explain, give an example, mention trade-offs'}</span></div></div>
        <div className="mt-4 flex flex-wrap justify-between gap-2">
          <Button variant="secondary" disabled={i === 0} onClick={() => go(i - 1)}>Previous</Button>
          <div className="flex gap-2"><Button onClick={submit} loading={busy} icon={Send}>{q.answered ? 'Resubmit answer' : 'Submit answer'}</Button>{i < iv.questions.length - 1 && <Button variant="soft" onClick={() => go(i + 1)}>{q.answered ? 'Next' : 'Skip'}</Button>}</div>
        </div>
      </Card>
      {fb?.rubric && (
        <Card className="mt-4 animate-[fade-up_.3s_ease-out_both]">
          <div className="mb-3 flex items-center justify-between"><h3 className="font-semibold text-navy-900">Answer feedback</h3><Badge tone={scoreTone(fb.score)}>{Math.round(fb.score)}/100</Badge></div>
          <Rubric rubric={fb.rubric} />
          <div className="mt-3 grid gap-3 text-sm md:grid-cols-2">{fb.feedback?.strengths?.length > 0 && <ul className="space-y-1 text-emerald-800">{fb.feedback.strengths.map((s) => <li key={s}>✓ {s}</li>)}</ul>}{fb.feedback?.improvements?.length > 0 && <ul className="space-y-1 text-amber-800">{fb.feedback.improvements.map((s) => <li key={s}>→ {s}</li>)}</ul>}</div>
        </Card>)}
      <ConfirmDialog open={confirm} title="Finish interview?" message={`You answered ${answeredCount} of ${iv.total_questions} questions. Unanswered questions score 0. You can't edit answers after finishing.`} confirmLabel="Finish & evaluate" loading={busy} onConfirm={finish} onClose={() => setConfirm(false)} />
    </div>
  )
}
