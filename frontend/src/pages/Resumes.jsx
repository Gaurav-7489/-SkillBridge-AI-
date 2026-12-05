import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { CartesianGrid, Radar, RadarChart, PolarAngleAxis, PolarGrid, ResponsiveContainer } from 'recharts'
import { AlertCircle, CheckCircle2, Eye, FileText, Lightbulb, Trash2, UploadCloud } from 'lucide-react'
import api, { errorMessage } from '../services/api'
import useApi from '../hooks/useApi'
import { useToast } from '../context/ToastContext'
import { Badge, Button, Card, CardHeader, CardSkeleton, ConfirmDialog, EmptyState, ErrorState, PageHeader, ProgressBar, ScoreRing, Tabs, cx } from '../components/ui'
import { fmtBytes, fmtDate, scoreTone } from '../utils/format'

function UploadZone({ onDone }) {
  const [drag, setDrag] = useState(false)
  const [busy, setBusy] = useState(false)
  const input = useRef(null)
  const toast = useToast()
  const nav = useNavigate()

  const send = async (file) => {
    if (!file) return
    if (!/\.(pdf|docx)$/i.test(file.name)) return toast.error('Only PDF and DOCX files are supported')
    if (file.size > 5 * 1024 * 1024) return toast.error('File is too large (max 5 MB)')
    const fd = new FormData(); fd.append('file', file)
    setBusy(true)
    try {
      const { data } = await api.post('/resumes/upload', fd)
      toast.success(`Analysis complete: ${data.skill_count ?? data.skills?.length} skills detected`)
      onDone?.(); nav(`/app/resumes/${data.id}`)
    } catch (e) { toast.error(errorMessage(e)) } finally { setBusy(false) }
  }
  return (
    <div onDragOver={(e) => { e.preventDefault(); setDrag(true) }} onDragLeave={() => setDrag(false)} onDrop={(e) => { e.preventDefault(); setDrag(false); send(e.dataTransfer.files[0]) }}
      className={cx('rounded-2xl border-2 border-dashed p-10 text-center transition', drag ? 'border-brand-500 bg-brand-50' : 'border-slate-300 bg-white')}>
      <span className="mx-auto mb-3 grid h-14 w-14 place-items-center rounded-2xl bg-brand-50 text-brand-600"><UploadCloud className="h-7 w-7" /></span>
      <p className="font-semibold text-navy-900">{busy ? 'Analysing your resume…' : 'Drag & drop your resume here'}</p>
      <p className="mt-1 text-sm text-slate-500">PDF or DOCX, up to 5 MB. Text-based files only (no scanned images).</p>
      <input ref={input} type="file" accept=".pdf,.docx" className="hidden" onChange={(e) => { send(e.target.files[0]); e.target.value = '' }} aria-label="Choose resume file" />
      <Button className="mt-4" loading={busy} onClick={() => input.current.click()}>Choose file</Button>
    </div>
  )
}

export function Resumes() {
  const { data, loading, error, reload } = useApi('/resumes')
  const [del, setDel] = useState(null)
  const toast = useToast()
  const remove = async () => {
    try { await api.delete(`/resumes/${del.id}`); toast.success('Resume deleted'); setDel(null); reload() } catch (e) { toast.error(errorMessage(e)) }
  }
  return (
    <div>
      <PageHeader title="Resume Analyzer" subtitle="Upload your resume to extract skills, check completeness and get improvement guidance." />
      <UploadZone onDone={reload} />
      <h2 className="mb-3 mt-8 font-semibold text-navy-900">Your resumes</h2>
      {error ? <ErrorState message={error} onRetry={reload} /> : loading ? <CardSkeleton /> : !data.length ? (
        <EmptyState icon={FileText} title="No resumes yet" message="Upload one above to get your first analysis." />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {data.map((r) => (
            <Card key={r.id} className="flex items-center gap-4">
              <ScoreRing value={r.completeness || 0} size={72} />
              <div className="min-w-0 flex-1">
                <Link to={`/app/resumes/${r.id}`} className="block truncate font-semibold text-navy-900 hover:text-brand-600">{r.filename}</Link>
                <p className="text-xs text-slate-500">{r.file_type.toUpperCase()} · {fmtBytes(r.file_size)} · {fmtDate(r.created_at)}</p>
                <p className="mt-1 text-sm text-slate-600">{r.skill_count} skills detected</p>
              </div>
              <div className="flex flex-col gap-1"><Link to={`/app/resumes/${r.id}`}><Button size="sm" variant="soft" icon={Eye}>View</Button></Link><Button size="sm" variant="ghost" icon={Trash2} onClick={() => setDel(r)} aria-label={`Delete ${r.filename}`}>Delete</Button></div>
            </Card>
          ))}
        </div>
      )}
      <ConfirmDialog open={!!del} danger title="Delete resume?" message={`"${del?.filename}" and its detected skills will be permanently removed.`} confirmLabel="Delete" onConfirm={remove} onClose={() => setDel(null)} />
    </div>
  )
}

function Preview({ resume }) {
  const [url, setUrl] = useState(null)
  useEffect(() => {
    if (resume.file_type !== 'pdf') return
    let u; let alive = true
    api.get(`/resumes/${resume.id}/file`, { responseType: 'blob' }).then((r) => { if (alive) { u = URL.createObjectURL(new Blob([r.data], { type: 'application/pdf' })); setUrl(u) } }).catch(() => {})
    return () => { alive = false; if (u) URL.revokeObjectURL(u) }
  }, [resume.id, resume.file_type])
  if (resume.file_type === 'pdf') return url ? <iframe title="Resume preview" src={url} className="h-[640px] w-full rounded-xl border border-slate-200" /> : <div className="skeleton h-[640px]" />
  return <pre className="max-h-[640px] overflow-auto whitespace-pre-wrap rounded-xl bg-slate-50 p-4 text-xs leading-relaxed text-slate-700">{resume.text}</pre>
}

export function ResumeDetail() {
  const { id } = useParams()
  const { data: r, loading, error, reload } = useApi(`/resumes/${id}`)
  const [tab, setTab] = useState('analysis')
  if (error) return <ErrorState message={error} onRetry={reload} />
  if (loading || !r) return <div className="space-y-4"><CardSkeleton rows={4} /><CardSkeleton /></div>
  const a = r.analysis || {}
  const p = r.parsed || {}
  const tech = r.skills.filter((s) => s.skill_type === 'technical')
  const soft = r.skills.filter((s) => s.skill_type === 'soft')
  const cats = Object.entries(tech.reduce((m, s) => ((m[s.category] = (m[s.category] || 0) + 1), m), {})).map(([category, count]) => ({ category: category.replace(' & ', ' / '), count }))
  const bd = a.completeness_breakdown || {}
  const MAXP = { contact: 15, summary: 10, education: 15, experience: 15, projects: 15, skills: 15, certifications: 8, achievements: 7 }

  return (
    <div>
      <PageHeader title={r.filename} subtitle={`Uploaded ${fmtDate(r.created_at)} · ${r.file_type.toUpperCase()} · ${fmtBytes(r.file_size)}`}
        actions={<><Link to="/app/improve"><Button variant="soft">Improve this resume</Button></Link><Link to="/app/jobs"><Button>Find matching jobs</Button></Link></>} />
      <div className="grid gap-6 lg:grid-cols-5">
        <div className="space-y-6 lg:col-span-3">
          <Tabs value={tab} onChange={setTab} tabs={[{ id: 'analysis', label: 'Analysis' }, { id: 'skills', label: 'Skills', count: r.skills.length }, { id: 'extracted', label: 'Extracted info' }]} />
          {tab === 'analysis' && (
            <>
              <Card>
                <div className="flex flex-wrap items-center gap-6">
                  <ScoreRing value={a.completeness || 0} label="Complete" />
                  <div className="min-w-48 flex-1 space-y-2">
                    {Object.entries(MAXP).map(([k, max]) => (
                      <div key={k} className="flex items-center gap-3 text-xs"><span className="w-24 capitalize text-slate-600">{k}</span><ProgressBar value={((bd[k] || 0) / max) * 100} tone={bd[k] ? 'emerald' : 'red'} className="flex-1" /><span className="w-10 text-right text-slate-400">{bd[k] || 0}/{max}</span></div>
                    ))}
                  </div>
                </div>
                {a.missing_sections?.length > 0 && <p className="mt-4 rounded-xl bg-amber-50 p-3 text-sm text-amber-800"><b>Missing sections:</b> {a.missing_sections.join(', ')}</p>}
              </Card>
              <div className="grid gap-6 md:grid-cols-2">
                <Card><CardHeader title="Strengths" icon={CheckCircle2} />{a.strengths?.length ? <ul className="space-y-2 text-sm text-slate-700">{a.strengths.map((s) => <li key={s} className="flex gap-2"><CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-500" />{s}</li>)}</ul> : <p className="text-sm text-slate-500">None detected yet.</p>}</Card>
                <Card><CardHeader title="Weaknesses" icon={AlertCircle} />{a.weaknesses?.length ? <ul className="space-y-2 text-sm text-slate-700">{a.weaknesses.map((s) => <li key={s} className="flex gap-2"><AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-amber-500" />{s}</li>)}</ul> : <p className="text-sm text-slate-500">No major weaknesses found.</p>}</Card>
              </div>
              <Card><CardHeader title="Improvement recommendations" icon={Lightbulb} />
                <ul className="list-inside list-disc space-y-1.5 text-sm text-slate-700">{(a.recommendations || []).map((s) => <li key={s}>{s}</li>)}</ul>
                {a.stats && <div className="mt-4 grid grid-cols-2 gap-3 border-t border-slate-100 pt-4 text-center text-xs text-slate-500 sm:grid-cols-4">
                  {[['Bullets', a.stats.bullet_count], ['Action verbs', `${Math.round(a.stats.action_verb_ratio * 100)}%`], ['With metrics', `${Math.round(a.stats.metric_ratio * 100)}%`], ['Words', a.stats.word_count]].map(([l, v]) => <div key={l}><div className="text-lg font-bold text-navy-900">{v}</div>{l}</div>)}
                </div>}
              </Card>
            </>
          )}
          {tab === 'skills' && (
            <>
              <Card><CardHeader title="Technical skills" subtitle="Only skills that literally appear in your resume. Confidence reflects where they appear." />
                <div className="grid gap-2 sm:grid-cols-2">{tech.map((s) => (
                  <div key={s.skill_id} className="rounded-xl border border-slate-100 p-3" title={s.evidence?.[0]}>
                    <div className="flex items-center justify-between"><span className="font-medium text-navy-900">{s.name}</span><Badge tone={s.confidence >= 0.8 ? 'emerald' : 'brand'}>{Math.round(s.confidence * 100)}%</Badge></div>
                    <p className="text-xs text-slate-500">{s.category} · {s.mentions}× · seen in {s.sections.join(', ')}</p>
                    <p className="mt-1 truncate text-xs italic text-slate-400">“…{s.evidence?.[0]}…”</p>
                  </div>))}</div>
                {!tech.length && <p className="text-sm text-slate-500">No technical skills detected.</p>}
              </Card>
              <Card><CardHeader title="Soft skills" />{soft.length ? <div className="flex flex-wrap gap-2">{soft.map((s) => <Badge key={s.skill_id} tone="violet">{s.name}</Badge>)}</div> : <p className="text-sm text-slate-500">No soft skills detected. Show them through examples in your bullets.</p>}</Card>
              {cats.length > 2 && <Card><CardHeader title="Skill distribution" /><div className="h-64"><ResponsiveContainer><RadarChart data={cats}><PolarGrid /><PolarAngleAxis dataKey="category" fontSize={11} /><Radar dataKey="count" stroke="#2563eb" fill="#2563eb" fillOpacity={0.3} /></RadarChart></ResponsiveContainer></div></Card>}
            </>
          )}
          {tab === 'extracted' && (
            <Card><CardHeader title="Extracted information" subtitle="Check these — extraction is rule-based and can miss unusual layouts." />
              <dl className="grid gap-x-6 gap-y-3 text-sm sm:grid-cols-2">
                {[['Name', p.name], ['Email', p.email], ['Phone', p.phone], ['LinkedIn', p.linkedin], ['GitHub', p.github], ['Experience', p.experience_months ? `${Math.floor(p.experience_months / 12)}y ${p.experience_months % 12}m (from dated roles)` : null]].map(([k, v]) => (
                  <div key={k}><dt className="text-xs uppercase text-slate-400">{k}</dt><dd className="font-medium text-slate-800">{v || <span className="font-normal text-slate-400">Not detected</span>}</dd></div>))}
              </dl>
              {[['Education', p.education?.map((e) => [e.degree, e.institution, e.year, e.grade].filter(Boolean).join(' · '))], ['Projects', p.projects?.map((x) => x.title)], ['Certifications', p.certifications], ['Achievements', p.achievements]].map(([t, items]) => (
                <div key={t} className="mt-5"><h4 className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-slate-400">{t}</h4>{items?.length ? <ul className="space-y-1 text-sm text-slate-700">{items.map((i, n) => <li key={n}>• {i}</li>)}</ul> : <p className="text-sm text-slate-400">Not detected</p>}</div>))}
            </Card>
          )}
        </div>
        <div className="lg:col-span-2"><Card className="sticky top-24"><CardHeader title="Document preview" />{<Preview resume={r} />}</Card></div>
      </div>
    </div>
  )
}
