import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { AlertTriangle, Check, Download, FileText, Wand2, X } from 'lucide-react'
import api, { errorMessage } from '../services/api'
import useApi from '../hooks/useApi'
import { useToast } from '../context/ToastContext'
import { Badge, Button, Card, CardHeader, CardSkeleton, EmptyState, PageHeader, Select, Tabs, Textarea, cx } from '../components/ui'

const TYPE_LABEL = { weak_phrase: 'Weak phrasing', first_person: 'First person', no_action_verb: 'No action verb', no_metric: 'No measurable result', too_short: 'Too short' }

export default function Improver() {
  const toast = useToast()
  const { data: resumes, loading } = useApi('/resumes')
  const { data: jobs } = useApi('/jobs', { page_size: 50 })
  const [rid, setRid] = useState('')
  const [jid, setJid] = useState('')
  const [res, setRes] = useState(null)
  const [busy, setBusy] = useState(false)
  const [tab, setTab] = useState('bullets')
  const [edits, setEdits] = useState({})      // suggestion id -> edited text
  const [accepted, setAccepted] = useState({}) // suggestion id -> true
  const [extra, setExtra] = useState({})       // skill name -> confirmed
  const [draft, setDraft] = useState(null)
  const [exporting, setExporting] = useState(false)

  useEffect(() => { if (resumes?.length && !rid) setRid(String(resumes[0].id)) }, [resumes]) // eslint-disable-line

  const analyse = async () => {
    setBusy(true); setDraft(null); setAccepted({}); setEdits({}); setExtra({})
    try { const { data } = await api.post('/improve/analyze', { resume_id: Number(rid), job_id: jid ? Number(jid) : null }); setRes(data); setTab('bullets') }
    catch (e) { toast.error(errorMessage(e)) } finally { setBusy(false) }
  }
  const text = (s) => edits[s.id] ?? s.suggested
  const hasPlaceholder = (s) => /\[[^\]]+\]/.test(text(s))
  const accept = (s) => {
    if (hasPlaceholder(s)) return toast.error('Replace the [bracketed placeholder] with your real details (or edit the text) before accepting')
    setAccepted({ ...accepted, [s.id]: true })
  }
  const makeDraft = async () => {
    const acc = res.bullet_suggestions.filter((s) => accepted[s.id]).map((s) => ({ original: s.original, replacement: text(s) }))
    setBusy(true)
    try { const { data } = await api.post('/improve/draft', { resume_id: Number(rid), accepted: acc, extra_skills: Object.keys(extra).filter((k) => extra[k]) }); setDraft(data); setTab('draft'); toast.success(`Draft built with ${acc.length} accepted change(s)`) }
    catch (e) { toast.error(errorMessage(e)) } finally { setBusy(false) }
  }
  const exportPdf = async () => {
    setExporting(true)
    try {
      const { data } = await api.post('/improve/export-pdf', draft, { responseType: 'blob' })
      const url = URL.createObjectURL(new Blob([data], { type: 'application/pdf' }))
      const a = document.createElement('a'); a.href = url; a.download = 'improved-resume.pdf'; a.click(); URL.revokeObjectURL(url)
    } catch (e) { toast.error(errorMessage(e)) } finally { setExporting(false) }
  }
  const setLines = (si, txt) => setDraft({ ...draft, sections: draft.sections.map((s, n) => (n === si ? { ...s, lines: txt.split('\n') } : s)) })

  if (loading) return <CardSkeleton rows={4} />
  if (!resumes?.length) return <div><PageHeader title="Resume Improver" /><EmptyState icon={FileText} title="Upload a resume first" message="The improver works on a resume you've uploaded." action={<Link to="/app/resumes"><Button>Upload resume</Button></Link>} /></div>
  const nAcc = Object.values(accepted).filter(Boolean).length

  return (
    <div>
      <PageHeader title="Resume Improver" subtitle="Review suggestions, edit them so they're accurate, and build a draft. We never add jobs, degrees, certificates or achievements you didn't write." />
      <Card className="mb-6"><div className="grid gap-4 md:grid-cols-3">
        <Select id="resume" label="Resume" value={rid} onChange={(e) => setRid(e.target.value)}>{resumes.map((r) => <option key={r.id} value={r.id}>{r.filename}</option>)}</Select>
        <Select id="job" label="Tailor to a job (optional)" value={jid} onChange={(e) => setJid(e.target.value)}><option value="">General improvements</option>{(jobs?.items || []).map((j) => <option key={j.id} value={j.id}>{j.title} — {j.company}</option>)}</Select>
        <div className="flex items-end"><Button className="w-full" icon={Wand2} loading={busy && !res} onClick={analyse}>Analyse resume</Button></div>
      </div></Card>

      {res && (
        <div className="space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <Tabs value={tab} onChange={setTab} tabs={[{ id: 'bullets', label: 'Bullet points', count: res.bullet_suggestions.length }, { id: 'keywords', label: 'Job keywords', count: res.missing_keywords.length }, { id: 'projects', label: 'Projects', count: res.project_suggestions.length }, { id: 'skills', label: 'Skills section' }, { id: 'draft', label: 'Draft' }]} />
            <Button onClick={makeDraft} loading={busy} disabled={false}>Build draft ({nAcc} change{nAcc !== 1 && 's'})</Button>
          </div>
          <p className="rounded-xl bg-amber-50 px-4 py-2.5 text-sm text-amber-800"><AlertTriangle className="mr-1.5 inline h-4 w-4" />{res.guidance}</p>

          {tab === 'bullets' && (res.bullet_suggestions.length ? res.bullet_suggestions.map((s) => (
            <Card key={s.id} className={cx(accepted[s.id] && 'border-emerald-300 bg-emerald-50/30')}>
              <div className="mb-2 flex items-center gap-2"><Badge tone="amber">{TYPE_LABEL[s.type]}</Badge>{accepted[s.id] && <Badge tone="emerald"><Check className="h-3 w-3" />Accepted</Badge>}</div>
              <p className="text-xs font-medium uppercase text-slate-400">Original</p><p className="mb-3 text-sm text-slate-600">{s.original}</p>
              <Textarea id={`s-${s.id}`} label="Suggested (edit freely)" value={text(s)} onChange={(e) => { setEdits({ ...edits, [s.id]: e.target.value }); setAccepted({ ...accepted, [s.id]: false }) }} rows={2} className="min-h-16" />
              <p className="mt-1.5 text-xs text-slate-500">{s.reason}</p>
              {hasPlaceholder(s) && <p className="mt-1 text-xs font-medium text-amber-700">Fill in the [bracketed] part with real details, or delete it.</p>}
              <div className="mt-3 flex gap-2">{accepted[s.id] ? <Button size="sm" variant="secondary" icon={X} onClick={() => setAccepted({ ...accepted, [s.id]: false })}>Undo</Button> : <Button size="sm" icon={Check} onClick={() => accept(s)}>Accept</Button>}</div>
            </Card>)) : <EmptyState title="No weak bullets found" message="Your bullet points already read well. Try tailoring to a job for keyword suggestions." />)}

          {tab === 'keywords' && (
            <Card><CardHeader title="Missing keywords" subtitle={res.job ? `For ${res.job.title} at ${res.job.company}` : 'Choose a job above to see keyword gaps'} />
              {res.missing_keywords.length ? <><p className="mb-3 text-sm text-slate-600">Tick a skill <b>only if you genuinely have it</b> — it will be listed under “Additional (confirmed by you)”. Otherwise treat it as a learning goal.</p>
                <div className="grid gap-2 sm:grid-cols-2">{res.missing_keywords.map((k) => (
                  <label key={k.name} className="flex cursor-pointer items-center gap-3 rounded-xl border border-slate-200 p-3 hover:bg-slate-50"><input type="checkbox" className="h-4 w-4 accent-brand-600" checked={!!extra[k.name]} onChange={(e) => setExtra({ ...extra, [k.name]: e.target.checked })} /><span className="flex-1 text-sm font-medium text-navy-900">{k.name}</span><Badge tone={k.is_required ? 'red' : 'slate'}>{k.is_required ? 'required' : 'optional'}</Badge></label>))}</div>
                {res.other_terms.length > 0 && <div className="mt-4"><p className="mb-1.5 text-xs font-semibold uppercase text-slate-400">Other job-description terms not in your resume</p><div className="flex flex-wrap gap-1.5">{res.other_terms.map((t) => <Badge key={t}>{t}</Badge>)}</div></div>}</> : <p className="text-sm text-slate-500">{res.job ? 'Your resume already covers every skill this job lists.' : 'No job selected.'}</p>}
            </Card>)}

          {tab === 'projects' && (res.project_suggestions.length ? res.project_suggestions.map((p) => (
            <Card key={p.id}><h3 className="font-semibold text-navy-900">{p.project}</h3>{p.detected_tech.length > 0 && <div className="mt-1 flex flex-wrap gap-1.5">{p.detected_tech.map((t) => <Badge key={t} tone="brand">{t}</Badge>)}</div>}
              <ul className="mt-3 list-inside list-disc space-y-1 text-sm text-slate-700">{p.suggestions.map((s) => <li key={s}>{s}</li>)}</ul></Card>)) : <EmptyState title="Projects look good" message="Each project has details, technologies and results." />)}

          {tab === 'skills' && (
            <Card><CardHeader title="Suggested skills presentation" subtitle="Your detected skills grouped by category — copy into your resume's Skills section." />
              {res.skills_presentation.map((g) => <p key={g.category} className="mb-1.5 text-sm"><b className="text-navy-900">{g.category}:</b> <span className="text-slate-700">{g.skills.join(', ')}</span></p>)}</Card>)}

          {tab === 'draft' && (draft ? (
            <Card><CardHeader title="Improved resume draft" subtitle="Editable. Review everything before exporting." action={<Button icon={Download} loading={exporting} onClick={exportPdf}>Export PDF</Button>} />
              <div className="grid gap-4 sm:grid-cols-2"><div><label className="mb-1 block text-sm font-medium text-slate-700">Name</label><input value={draft.name} onChange={(e) => setDraft({ ...draft, name: e.target.value })} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" /></div>
                <div><label className="mb-1 block text-sm font-medium text-slate-700">Contact line</label><input value={draft.contact} onChange={(e) => setDraft({ ...draft, contact: e.target.value })} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" /></div></div>
              {draft.sections.map((s, si) => <div key={s.title} className="mt-4"><label className="mb-1 block text-sm font-semibold text-navy-900">{s.title}</label><textarea value={s.lines.join('\n')} onChange={(e) => setLines(si, e.target.value)} rows={Math.min(14, s.lines.length + 1)} className="w-full rounded-xl border border-slate-200 p-3 font-mono text-xs leading-relaxed" /></div>)}
            </Card>) : <EmptyState icon={FileText} title="No draft yet" message="Accept some suggestions and click “Build draft”." />)}
        </div>
      )}
    </div>
  )
}
