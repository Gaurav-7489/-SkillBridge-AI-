import { Link } from 'react-router-dom'
import { ArrowRight, BarChart3, Briefcase, CheckCircle2, ClipboardList, FileSearch, Map, MessageSquare, ShieldCheck, Target, Upload, Wrench, Menu, X } from 'lucide-react'
import { useState } from 'react'
import useApi from '../hooks/useApi'
import { Button, Logo, Skeleton } from '../components/ui'
import { useAuth } from '../context/AuthContext'

const FEATURES = [
  { icon: FileSearch, title: 'Resume analyzer', text: 'Upload a PDF or DOCX. We extract skills, projects, education and certifications — and only report what is actually written.' },
  { icon: Briefcase, title: 'Explainable job matching', text: 'TF-IDF + semantic similarity + required/optional skill coverage, with every component of the score shown.' },
  { icon: Target, title: 'Skill-gap analysis', text: 'See what you have, what to improve and what is missing for a target job or role, ranked by priority.' },
  { icon: Map, title: 'Personalised roadmap', text: 'Beginner-to-advanced plan with weekly goals, practice tasks and links from a curated resource catalogue.' },
  { icon: MessageSquare, title: 'Mock interviews', text: 'Technical, HR, behavioural and situational questions scored on a transparent five-point rubric.' },
  { icon: Wrench, title: 'Resume improver', text: 'Reword weak bullets, spot missing keywords and export a PDF draft — you approve every change.' },
  { icon: ClipboardList, title: 'Application tracker', text: 'Kanban board, list view, history and stats for every job you save or apply to.' },
  { icon: BarChart3, title: 'Career readiness', text: 'One documented score across skills, learning, interviews, projects and resume — tracked over time.' },
]
const STEPS = [
  { icon: Upload, title: 'Upload your resume', text: 'We parse it locally and detect your skills.' },
  { icon: Target, title: 'Pick a target role', text: 'Compare against real job descriptions in our database.' },
  { icon: Map, title: 'Follow your roadmap', text: 'Close gaps with focused weekly tasks.' },
  { icon: CheckCircle2, title: 'Practise & apply', text: 'Rehearse interviews and track applications.' },
]

function Stat({ value, label, loading }) {
  return (
    <div className="text-center">
      {loading ? <Skeleton className="mx-auto h-9 w-16" /> : <div className="text-3xl font-bold text-navy-900">{value}</div>}
      <div className="mt-1 text-sm text-slate-500">{label}</div>
    </div>
  )
}

function HeroPreview() {
  const rows = [['Python', 92], ['FastAPI', 78], ['PostgreSQL', 70], ['Docker', 35]]
  return (
    <div className="relative mx-auto w-full max-w-md" aria-hidden="true">
      <div className="absolute -inset-6 rounded-[2rem] bg-gradient-to-tr from-brand-200/60 via-transparent to-navy-700/10 blur-2xl" />
      <div className="relative rounded-3xl border border-slate-200 bg-white p-5 shadow-pop">
        <div className="mb-4 flex items-center justify-between">
          <div><p className="text-xs font-medium uppercase tracking-wide text-slate-400">Example preview</p><p className="font-semibold text-navy-900">Backend Developer · Match</p></div>
          <div className="grid h-14 w-14 place-items-center rounded-full border-4 border-brand-500 text-lg font-bold text-navy-900">74</div>
        </div>
        <div className="space-y-3">
          {rows.map(([n, v]) => (
            <div key={n}><div className="mb-1 flex justify-between text-xs"><span className="font-medium text-slate-700">{n}</span><span className="text-slate-400">{v}%</span></div>
              <div className="h-2 rounded-full bg-slate-100"><div className={`h-full rounded-full ${v < 50 ? 'bg-amber-400' : 'bg-brand-500'}`} style={{ width: `${v}%` }} /></div></div>
          ))}
        </div>
        <div className="mt-5 rounded-xl bg-amber-50 p-3 text-xs text-amber-800">Missing required skill: <b>Docker</b> — added to your roadmap (≈ 20 h).</div>
      </div>
    </div>
  )
}

export default function Landing() {
  const { user } = useAuth()
  const { data, loading } = useApi('/public/stats')
  const [open, setOpen] = useState(false)
  const dash = user ? (user.role === 'admin' ? '/admin' : '/app') : null
  return (
    <div className="bg-white">
      <header className="sticky top-0 z-30 border-b border-slate-100 bg-white/80 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
          <Logo />
          <nav className="hidden items-center gap-8 text-sm font-medium text-slate-600 md:flex" aria-label="Primary">
            <a href="#features" className="hover:text-navy-900">Features</a><a href="#how" className="hover:text-navy-900">How it works</a><a href="#trust" className="hover:text-navy-900">Transparency</a>
          </nav>
          <div className="hidden items-center gap-2 md:flex">
            {dash ? <Link to={dash}><Button>Open dashboard</Button></Link> : <><Link to="/login"><Button variant="ghost">Log in</Button></Link><Link to="/register"><Button>Get started free</Button></Link></>}
          </div>
          <button className="rounded-xl p-2 md:hidden" onClick={() => setOpen(!open)} aria-label="Toggle menu">{open ? <X /> : <Menu />}</button>
        </div>
        {open && (
          <div className="space-y-2 border-t border-slate-100 p-4 md:hidden">
            <a href="#features" onClick={() => setOpen(false)} className="block py-1 text-sm">Features</a><a href="#how" onClick={() => setOpen(false)} className="block py-1 text-sm">How it works</a>
            {dash ? <Link to={dash}><Button className="w-full">Open dashboard</Button></Link> : <div className="flex gap-2"><Link className="flex-1" to="/login"><Button variant="secondary" className="w-full">Log in</Button></Link><Link className="flex-1" to="/register"><Button className="w-full">Sign up</Button></Link></div>}
          </div>
        )}
      </header>

      <section className="relative overflow-hidden">
        <div className="hero-grid absolute inset-0 [mask-image:linear-gradient(to_bottom,black,transparent)]" />
        <div className="relative mx-auto grid max-w-7xl items-center gap-12 px-4 py-16 sm:px-6 lg:grid-cols-2 lg:py-24">
          <div className="animate-[fade-up_.5s_ease-out_both]">
            <span className="inline-flex items-center gap-2 rounded-full border border-brand-200 bg-brand-50 px-3 py-1 text-xs font-medium text-brand-700"><ShieldCheck className="h-3.5 w-3.5" /> Works without paid APIs · Your resume stays private</span>
            <h1 className="mt-5 text-4xl font-bold leading-[1.1] tracking-tight text-navy-900 sm:text-5xl lg:text-6xl">Close the gap between <span className="text-brand-600">your skills</span> and the job you want.</h1>
            <p className="mt-5 max-w-xl text-lg leading-relaxed text-slate-600">SkillBridge AI reads your resume, compares it with real job descriptions, shows exactly what is missing and builds a plan to get there — with interview practice and an application tracker in the same place.</p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to={dash || '/register'}><Button size="lg" icon={ArrowRight}>{dash ? 'Go to dashboard' : 'Analyse my resume'}</Button></Link>
              {!dash && <Link to="/login"><Button size="lg" variant="secondary">I already have an account</Button></Link>}
            </div>
          </div>
          <HeroPreview />
        </div>
      </section>

      <section className="border-y border-slate-100 bg-slate-50/60 py-10" aria-label="Platform statistics">
        <div className="mx-auto grid max-w-5xl grid-cols-2 gap-8 px-4 md:grid-cols-4">
          <Stat loading={loading} value={data?.skills} label="Skills in taxonomy" />
          <Stat loading={loading} value={data?.jobs} label="Job listings" />
          <Stat loading={loading} value={data?.resumes_analysed} label="Resumes analysed" />
          <Stat loading={loading} value={data?.interviews_completed} label="Interviews completed" />
        </div>
        <p className="mt-4 text-center text-xs text-slate-400">Live counts from the platform database. Seeded job listings are illustrative samples.</p>
      </section>

      <section id="features" className="mx-auto max-w-7xl px-4 py-20 sm:px-6">
        <div className="mx-auto max-w-2xl text-center"><h2 className="text-3xl font-bold tracking-tight text-navy-900">One workflow, from resume to offer</h2><p className="mt-3 text-slate-600">Every module feeds the next, so your skills, roadmap, interviews and applications stay connected.</p></div>
        <div className="mt-12 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {FEATURES.map(({ icon: Icon, title, text }) => (
            <div key={title} className="group rounded-2xl border border-slate-200 bg-white p-6 transition hover:-translate-y-1 hover:border-brand-200 hover:shadow-card">
              <span className="grid h-11 w-11 place-items-center rounded-xl bg-navy-900 text-brand-300 transition group-hover:bg-brand-600 group-hover:text-white"><Icon className="h-5 w-5" /></span>
              <h3 className="mt-4 font-semibold text-navy-900">{title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">{text}</p>
            </div>
          ))}
        </div>
      </section>

      <section id="how" className="bg-navy-900 py-20 text-white">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <h2 className="text-center text-3xl font-bold tracking-tight">How it works</h2>
          <ol className="mt-12 grid gap-8 md:grid-cols-4">
            {STEPS.map(({ icon: Icon, title, text }, i) => (
              <li key={title} className="relative">
                <span className="mb-4 grid h-12 w-12 place-items-center rounded-2xl bg-white/10 text-brand-300"><Icon className="h-6 w-6" /></span>
                <p className="text-sm font-medium text-brand-300">Step {i + 1}</p>
                <h3 className="mt-1 text-lg font-semibold">{title}</h3>
                <p className="mt-1 text-sm text-slate-300">{text}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <section id="trust" className="mx-auto max-w-4xl px-4 py-20 sm:px-6">
        <h2 className="text-center text-3xl font-bold tracking-tight text-navy-900">Honest by design</h2>
        <div className="mt-10 grid gap-4 sm:grid-cols-2">
          {[
            ['Match scores are not hiring odds', 'They measure how well your resume aligns with a job description. We never present them as the chance of getting hired.'],
            ['Nothing is invented', 'Skills come only from words in your resume. Rewrite suggestions never add employers, degrees, certifications or achievements.'],
            ['Interview scores are practice signals', 'A transparent rubric, not a human interviewer or a validated hiring assessment.'],
            ['Your documents are private', 'Resumes are stored behind authenticated, owner-only endpoints and can be deleted at any time.'],
          ].map(([t, d]) => (
            <div key={t} className="rounded-2xl border border-slate-200 p-5"><h3 className="flex items-center gap-2 font-semibold text-navy-900"><CheckCircle2 className="h-5 w-5 text-emerald-500" />{t}</h3><p className="mt-2 text-sm leading-relaxed text-slate-600">{d}</p></div>
          ))}
        </div>
        <div className="mt-12 text-center"><Link to={dash || '/register'}><Button size="lg" icon={ArrowRight}>{dash ? 'Go to dashboard' : 'Create your free account'}</Button></Link></div>
      </section>

      <footer className="border-t border-slate-100 bg-slate-50">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-3 px-4 py-8 text-sm text-slate-500 sm:flex-row sm:px-6">
          <Logo />
          <p>© {new Date().getFullYear()} SkillBridge AI — a final-year BCA (AI/ML) project.</p>
          <div className="flex gap-4"><Link to="/login" className="hover:text-navy-900">Log in</Link><Link to="/register" className="hover:text-navy-900">Register</Link></div>
        </div>
      </footer>
    </div>
  )
}
