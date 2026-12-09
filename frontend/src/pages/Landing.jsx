import { Link } from 'react-router-dom'
import { AnimatePresence, motion, useMotionValueEvent, useScroll, useTransform } from 'framer-motion'
import { ArrowRight, BarChart3, Briefcase, CheckCircle2, ClipboardList, FileSearch, Map, Menu, MessageSquare, ShieldCheck, Target, Upload, Wrench, X } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import useApi from '../hooks/useApi'
import { Logo, Skeleton, cx } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { CountUp, EASE, Marquee, Reveal, SplitWords, Spotlight } from '../components/motion'

const photo = (name) => `/images/landing/${name}.jpg`
const MLink = motion(Link)

const SKILLS = ['Python', 'FastAPI', 'PostgreSQL', 'Docker', 'React', 'Machine learning', 'SQL', 'Git', 'REST APIs', 'Kubernetes', 'System design', 'Data analysis']

const FEATURES = [
  { icon: FileSearch, title: 'Resume analyzer', text: 'Skills pulled only from what you wrote.', photo: 'feat-resume' },
  { icon: Briefcase, title: 'Explainable matching', text: 'Every point of the score, shown.', photo: 'feat-match' },
  { icon: Target, title: 'Skill-gap analysis', text: 'What you have, and what is missing.', photo: 'feat-gap' },
  { icon: Map, title: 'Personal roadmap', text: 'Weekly goals from a curated catalogue.', photo: 'feat-roadmap' },
  { icon: MessageSquare, title: 'Mock interviews', text: 'Rehearse, then get a clear score.', photo: 'feat-interview' },
  { icon: ClipboardList, title: 'Application tracker', text: 'A board for every role you pursue.', photo: 'feat-tracker' },
]
const EXTRAS = [
  { icon: Wrench, title: 'Resume improver', text: 'You approve every rewrite.', photo: 'feat-improve' },
  { icon: BarChart3, title: 'Career readiness', text: 'One score, tracked over time.', photo: 'feat-ready' },
]
const STEPS = [
  { icon: Upload, title: 'Upload your resume', text: 'We parse it locally and detect your skills.', photo: 'step-upload' },
  { icon: Target, title: 'Pick a target role', text: 'Compare against real job descriptions in our database.', photo: 'step-target' },
  { icon: Map, title: 'Follow your roadmap', text: 'Close gaps with focused weekly tasks.', photo: 'step-roadmap' },
  { icon: CheckCircle2, title: 'Practise and apply', text: 'Rehearse interviews and track applications.', photo: 'step-practise' },
]
const TRUST = [
  ['Scores are not hiring odds', 'They measure alignment with a job description.'],
  ['Nothing is invented', 'Skills come only from words in your resume.'],
  ['Interview scores are practice signals', 'A transparent rubric, not a hiring assessment.'],
  ['Your documents are private', 'Owner-only access, and you can delete them any time.'],
]

function Nav({ dash, scrolled, open, setOpen }) {
  const link = cx('text-sm font-medium transition', scrolled ? 'text-slate-600 hover:text-navy-900' : 'text-white/75 hover:text-white')
  return (
    <motion.header
      initial={{ y: -30, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      transition={{ duration: 0.8, ease: EASE }}
      className={cx('fixed inset-x-0 top-0 z-40 transition-[background-color,box-shadow,backdrop-filter] duration-500',
        scrolled ? 'bg-white/80 shadow-[0_1px_0_rgb(15_23_42/.06)] backdrop-blur-xl' : 'bg-transparent')}
    >
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
        <Link to="/" aria-label="SkillBridge AI home"><Logo light={!scrolled} /></Link>
        <nav className="hidden items-center gap-8 md:flex" aria-label="Primary">
          <a href="#features" className={link}>Features</a>
          <a href="#how" className={link}>How it works</a>
          <a href="#trust" className={link}>Transparency</a>
        </nav>
        <div className="hidden items-center gap-2 md:flex">
          {dash ? (
            <MLink to={dash} whileHover={{ y: -1 }} whileTap={{ scale: 0.97 }} className="rounded-xl bg-brand-600 px-4 py-2 text-sm font-medium text-white shadow-lg shadow-brand-600/30 hover:bg-brand-700">Open dashboard</MLink>
          ) : (
            <>
              <MLink to="/login" whileTap={{ scale: 0.97 }} className={cx('rounded-xl px-4 py-2 text-sm font-medium transition', scrolled ? 'text-slate-700 hover:bg-slate-100' : 'text-white/85 hover:bg-white/10')}>Log in</MLink>
              <MLink to="/register" whileHover={{ y: -1 }} whileTap={{ scale: 0.97 }} className="rounded-xl bg-brand-600 px-4 py-2 text-sm font-medium text-white shadow-lg shadow-brand-600/30 hover:bg-brand-700">Get started free</MLink>
            </>
          )}
        </div>
        <button className={cx('rounded-xl p-2 md:hidden', scrolled ? 'text-navy-900' : 'text-white')} onClick={() => setOpen(!open)} aria-label="Toggle menu" aria-expanded={open}>
          {open ? <X /> : <Menu />}
        </button>
      </div>
      <AnimatePresence>
        {open && (
          <motion.div initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: 'auto' }} exit={{ opacity: 0, height: 0 }} className="overflow-hidden border-t border-white/10 bg-navy-950/95 backdrop-blur-xl md:hidden">
            <div className="space-y-2 p-4 text-white">
              {[['#features', 'Features'], ['#how', 'How it works'], ['#trust', 'Transparency']].map(([href, label]) => (
                <a key={href} href={href} onClick={() => setOpen(false)} className="block py-2 text-base">{label}</a>
              ))}
              <div className="flex gap-2 pt-2">
                {dash ? <Link className="w-full rounded-xl bg-brand-600 py-2.5 text-center font-medium" to={dash}>Open dashboard</Link> : <>
                  <Link className="flex-1 rounded-xl border border-white/20 py-2.5 text-center font-medium" to="/login">Log in</Link>
                  <Link className="flex-1 rounded-xl bg-brand-600 py-2.5 text-center font-medium" to="/register">Sign up</Link>
                </>}
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.header>
  )
}

function MatchCard() {
  const rows = [['Python', 92], ['FastAPI', 78], ['PostgreSQL', 70], ['Docker', 35]]
  const C = 2 * Math.PI * 26
  return (
    <div className="relative mx-auto w-full max-w-md" aria-hidden="true">
      <motion.div
        initial={{ opacity: 0, y: 48, rotate: -2 }}
        animate={{ opacity: 1, y: 0, rotate: 0 }}
        transition={{ duration: 1, ease: EASE, delay: 0.35 }}
        className="relative rounded-3xl border border-white/15 bg-navy-900/60 p-6 text-white shadow-2xl shadow-black/40 backdrop-blur-xl"
      >
        <div className="mb-6 flex items-center justify-between">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-brand-300">Example match</p>
            <p className="mt-1 font-semibold">Backend Developer</p>
          </div>
          <div className="relative grid h-16 w-16 place-items-center">
            <svg viewBox="0 0 64 64" className="absolute inset-0 -rotate-90">
              <circle cx="32" cy="32" r="26" fill="none" stroke="rgba(255,255,255,.12)" strokeWidth="6" />
              <motion.circle cx="32" cy="32" r="26" fill="none" stroke="#60a5fa" strokeWidth="6" strokeLinecap="round"
                strokeDasharray={C} initial={{ strokeDashoffset: C }} animate={{ strokeDashoffset: C * (1 - 0.74) }}
                transition={{ duration: 1.6, ease: EASE, delay: 0.8 }} />
            </svg>
            <span className="text-lg font-bold">74</span>
          </div>
        </div>
        <div className="space-y-4">
          {rows.map(([name, v], i) => (
            <div key={name}>
              <div className="mb-1.5 flex justify-between text-xs">
                <span className="font-medium text-white/85">{name}</span>
                <span className="text-white/50">{v}%</span>
              </div>
              <div className="h-2 overflow-hidden rounded-full bg-white/10">
                <motion.div
                  className={cx('h-full rounded-full', v < 50 ? 'bg-gradient-to-r from-amber-300 to-amber-400' : 'bg-gradient-to-r from-brand-400 to-brand-600')}
                  initial={{ width: 0 }}
                  animate={{ width: `${v}%` }}
                  transition={{ duration: 1.2, ease: EASE, delay: 0.9 + i * 0.12 }}
                />
              </div>
            </div>
          ))}
        </div>
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 1.9 }} className="mt-6 flex items-center gap-3 rounded-2xl bg-amber-400/10 p-3 text-xs text-amber-200 ring-1 ring-amber-300/20">
          <span className="grid h-7 w-7 shrink-0 place-items-center rounded-lg bg-amber-400/20 text-amber-200">!</span>
          Docker is missing. Added to your roadmap, about 20 h.
        </motion.div>
      </motion.div>

      <motion.div
        animate={{ y: [0, -12, 0] }}
        transition={{ duration: 6, repeat: Infinity, ease: 'easeInOut' }}
        className="absolute -bottom-10 -left-10 hidden w-40 overflow-hidden rounded-2xl border border-white/20 bg-white shadow-2xl sm:block"
      >
        <img src={photo('feat-resume')} alt="" className="h-24 w-full object-cover" />
        <div className="flex items-center gap-2 px-3 py-2 text-xs font-semibold text-navy-900">
          <span className="grid h-4 w-4 place-items-center rounded-full bg-emerald-500 text-[9px] text-white">✓</span>
          Resume parsed
        </div>
      </motion.div>
    </div>
  )
}

function Hero({ dash }) {
  const ref = useRef(null)
  const { scrollYProgress } = useScroll({ target: ref, offset: ['start start', 'end start'] })
  const bgY = useTransform(scrollYProgress, [0, 1], ['0%', '30%'])
  return (
    <section ref={ref} className="relative isolate flex min-h-[100svh] items-center overflow-hidden bg-navy-950 text-white">
      <motion.div style={{ y: bgY }} className="absolute inset-0 -z-10">
        <motion.img
          src={photo('hero-team')}
          alt=""
          initial={{ scale: 1.15 }}
          animate={{ scale: 1 }}
          transition={{ duration: 2.4, ease: EASE }}
          className="h-full w-full object-cover opacity-70"
        />
      </motion.div>
      <div className="absolute inset-0 -z-10 bg-gradient-to-r from-navy-950 via-navy-950/80 to-navy-950/25" />
      <div className="absolute inset-0 -z-10 bg-gradient-to-t from-navy-950 via-transparent to-navy-950/60" />
      <div className="absolute -bottom-40 left-1/3 -z-10 h-[32rem] w-[32rem] rounded-full bg-brand-600/30 blur-[120px]" />

      <div className="mx-auto grid w-full max-w-7xl items-center gap-14 px-4 pb-32 pt-28 sm:px-6 lg:grid-cols-[1.05fr_.95fr] lg:pt-32">
        <div>
          <motion.span
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.15, duration: 0.7, ease: EASE }}
            className="inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/10 px-3.5 py-1.5 text-xs font-medium text-brand-100 backdrop-blur"
          >
            <ShieldCheck className="h-3.5 w-3.5 text-brand-300" /> Your resume stays private
          </motion.span>
          <h1 className="mt-6 text-5xl font-bold leading-[1.02] tracking-tight sm:text-6xl lg:text-7xl">
            <SplitWords segments={[{ t: 'Close the gap between' }, { t: 'your skills', accent: true }, { t: 'and the job you want.' }]} />
          </h1>
          <motion.p
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.9, duration: 0.8, ease: EASE }}
            className="mt-6 max-w-lg text-lg leading-relaxed text-white/75"
          >
            Upload your resume, see what a role needs, and follow a plan to close the gap.
          </motion.p>
          <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 1.05, duration: 0.8, ease: EASE }} className="mt-9 flex flex-wrap items-center gap-3">
            <MLink to={dash || '/register'} whileHover={{ y: -2 }} whileTap={{ scale: 0.97 }} className="group inline-flex items-center gap-2 rounded-2xl bg-white px-6 py-3.5 font-semibold text-navy-900 shadow-[0_18px_50px_-12px_rgb(96_165_250/.7)] transition hover:bg-brand-50">
              {dash ? 'Go to dashboard' : 'Analyse my resume'}
              <ArrowRight className="h-4 w-4 transition group-hover:translate-x-1" />
            </MLink>
            {!dash && (
              <MLink to="/login" whileHover={{ y: -2 }} whileTap={{ scale: 0.97 }} className="rounded-2xl border border-white/25 bg-white/5 px-6 py-3.5 font-semibold text-white backdrop-blur transition hover:bg-white/15">
                I already have an account
              </MLink>
            )}
          </motion.div>
        </div>
        <MatchCard />
      </div>

      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 2, duration: 1 }}
        className="absolute inset-x-0 bottom-0 border-t border-white/10 bg-navy-950/60 py-5 backdrop-blur"
      >
        <Marquee items={SKILLS} className="[mask-image:linear-gradient(90deg,transparent,black_10%,black_90%,transparent)]" />
      </motion.div>
    </section>
  )
}

function Stats({ data, loading }) {
  if (!loading && !data) return null
  const items = [
    ['Skills in taxonomy', data?.skills],
    ['Job listings', data?.jobs],
    ['Resumes analysed', data?.resumes_analysed],
    ['Interviews completed', data?.interviews_completed],
  ]
  return (
    <section aria-label="Platform statistics" className="relative bg-white py-20">
      <div className="mx-auto grid max-w-6xl grid-cols-2 gap-y-12 px-4 md:grid-cols-4 sm:px-6">
        {items.map(([label, value], i) => (
          <Reveal key={label} delay={i * 0.08} className="text-center md:border-l md:border-slate-100 md:first:border-l-0">
            <div className="text-5xl font-bold tracking-tight text-navy-900 sm:text-6xl">
              {loading ? <Skeleton className="mx-auto h-12 w-24" /> : <CountUp value={value} />}
            </div>
            <div className="mt-2 text-sm font-medium text-slate-500">{label}</div>
          </Reveal>
        ))}
      </div>
      <p className="mt-12 text-center text-xs text-slate-400">Live counts from the platform database. Seeded job listings are illustrative samples.</p>
    </section>
  )
}

function PhotoTile({ icon: Icon, title, text, image, index = 0, compact }) {
  const minH = compact ? 'min-h-[220px]' : 'min-h-[300px]'
  return (
    <Reveal delay={index * 0.08} className="h-full">
      <Spotlight className={cx('group relative h-full cursor-default rounded-3xl bg-navy-900 shadow-card', minH)}>
        <img src={photo(image)} alt="" loading="lazy" className="absolute inset-0 h-full w-full object-cover transition duration-[1100ms] ease-out group-hover:scale-110" />
        <div className="absolute inset-0 bg-gradient-to-t from-navy-950 via-navy-950/35 to-transparent transition duration-500 group-hover:from-navy-950/95" />
        <div className={cx('relative flex h-full flex-col justify-between p-6', minH)}>
          <span className="grid h-11 w-11 place-items-center rounded-2xl bg-white/15 text-white ring-1 ring-white/30 backdrop-blur transition duration-500 group-hover:-translate-y-0.5 group-hover:bg-brand-500">
            <Icon className="h-5 w-5" />
          </span>
          <div className="translate-y-1 transition duration-500 group-hover:translate-y-0">
            <h3 className="text-xl font-semibold text-white">{title}</h3>
            <p className="mt-1.5 text-sm text-white/80">{text}</p>
          </div>
        </div>
      </Spotlight>
    </Reveal>
  )
}

function Features() {
  return (
    <section id="features" className="relative bg-surface py-24">
      <div className="mx-auto max-w-7xl px-4 sm:px-6">
        <Reveal className="mb-14 max-w-2xl">
          <p className="text-sm font-semibold uppercase tracking-[0.18em] text-brand-600">The platform</p>
          <h2 className="mt-3 text-4xl font-bold tracking-tight text-navy-900 sm:text-5xl">One workflow, from resume to offer.</h2>
        </Reveal>
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map((f, i) => (
            <PhotoTile key={f.title} icon={f.icon} title={f.title} text={f.text} image={f.photo} index={i} />
          ))}
        </div>
        <div className="mt-5 grid gap-5 md:grid-cols-2">
          {EXTRAS.map((f, i) => (
            <PhotoTile key={f.title} icon={f.icon} title={f.title} text={f.text} image={f.photo} index={i} compact />
          ))}
        </div>
      </div>
    </section>
  )
}

function HowItWorks() {
  const [active, setActive] = useState(0)
  const cards = useRef([])
  useEffect(() => {
    let frame = 0
    const update = () => {
      frame = 0
      const mid = window.innerHeight * 0.55
      let best = 0
      let bestDist = Infinity
      cards.current.forEach((el, i) => {
        if (!el) return
        const r = el.getBoundingClientRect()
        const dist = Math.abs(r.top + r.height / 2 - mid)
        if (dist < bestDist) { bestDist = dist; best = i }
      })
      setActive(best)
    }
    const onScroll = () => { if (!frame) frame = requestAnimationFrame(update) }
    update()
    window.addEventListener('scroll', onScroll, { passive: true })
    window.addEventListener('resize', onScroll)
    return () => {
      window.removeEventListener('scroll', onScroll)
      window.removeEventListener('resize', onScroll)
      if (frame) cancelAnimationFrame(frame)
    }
  }, [])
  return (
    <section id="how" className="relative overflow-hidden bg-navy-950 py-24 text-white">
      <div className="absolute -left-40 top-1/3 h-96 w-96 rounded-full bg-brand-600/20 blur-[120px]" aria-hidden="true" />
      <div className="relative mx-auto grid max-w-7xl gap-12 px-4 sm:px-6 lg:grid-cols-2 lg:gap-20">
        <div className="lg:sticky lg:top-24 lg:h-[calc(100vh-7rem)] lg:self-start">
          <div className="relative h-[380px] overflow-hidden rounded-3xl sm:h-[460px] lg:h-full">
            <AnimatePresence mode="sync">
              <motion.img
                key={STEPS[active].photo}
                src={photo(STEPS[active].photo)}
                alt=""
                initial={{ opacity: 0, scale: 1.08 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0 }}
                transition={{ duration: 0.9, ease: EASE }}
                className="absolute inset-0 h-full w-full object-cover"
              />
            </AnimatePresence>
            <div className="absolute inset-0 bg-gradient-to-t from-navy-950 via-navy-950/10 to-transparent" />
            <div className="absolute bottom-6 left-6 right-6 flex items-end justify-between gap-4">
              <div className="rounded-2xl border border-white/20 bg-white/10 px-4 py-3 backdrop-blur-md">
                <p className="text-xs font-semibold uppercase tracking-[0.18em] text-brand-200">Step {String(active + 1).padStart(2, '0')}</p>
                <p className="mt-1 text-lg font-semibold">{STEPS[active].title}</p>
              </div>
              <div className="flex gap-1.5 pb-2" aria-hidden="true">
                {STEPS.map((_, i) => (
                  <span key={i} className={cx('h-1.5 rounded-full transition-all duration-500', i === active ? 'w-8 bg-brand-300' : 'w-1.5 bg-white/40')} />
                ))}
              </div>
            </div>
          </div>
        </div>

        <div className="flex flex-col gap-5 lg:py-[12vh]">
          <Reveal>
            <p className="text-sm font-semibold uppercase tracking-[0.18em] text-brand-300">Four steps</p>
            <h2 className="mt-3 text-4xl font-bold tracking-tight sm:text-5xl">How it works</h2>
          </Reveal>
          {STEPS.map(({ icon: Icon, title, text }, i) => (
            <div
              key={title}
              ref={(el) => { cards.current[i] = el }}
              className={cx('rounded-3xl border p-7 transition-all duration-500 lg:min-h-[200px]',
                active === i ? 'border-brand-400/40 bg-white/10 opacity-100' : 'border-white/10 bg-white/[.03] opacity-50')}
            >
              <span className={cx('grid h-12 w-12 place-items-center rounded-2xl transition-colors duration-500', active === i ? 'bg-brand-500 text-white' : 'bg-white/10 text-brand-300')}>
                <Icon className="h-6 w-6" />
              </span>
              <h3 className="mt-5 text-xl font-semibold">{title}</h3>
              <p className="mt-1.5 text-white/70">{text}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  )
}

function Trust() {
  return (
    <section id="trust" className="bg-white py-24">
      <div className="mx-auto grid max-w-7xl items-center gap-14 px-4 sm:px-6 lg:grid-cols-2">
        <Reveal className="relative h-[460px] overflow-hidden rounded-3xl lg:h-[560px]">
          <img src={photo('step-target')} alt="" loading="lazy" className="absolute inset-0 h-full w-full object-cover" />
          <div className="absolute inset-0 bg-gradient-to-t from-navy-950/90 via-navy-950/20 to-transparent" />
          <div className="absolute inset-x-6 bottom-6 rounded-2xl border border-white/20 bg-white/15 p-5 text-white backdrop-blur-md">
            <ShieldCheck className="mb-3 h-6 w-6 text-brand-200" />
            <p className="text-lg font-semibold leading-snug">Scores show alignment, never hiring odds.</p>
          </div>
        </Reveal>
        <div>
          <Reveal>
            <p className="text-sm font-semibold uppercase tracking-[0.18em] text-brand-600">Transparency</p>
            <h2 className="mt-3 text-4xl font-bold tracking-tight text-navy-900 sm:text-5xl">Honest by design.</h2>
          </Reveal>
          <ul className="mt-10 space-y-3">
            {TRUST.map(([t, d], i) => (
              <Reveal as="li" key={t} delay={i * 0.08} className="group flex gap-4 rounded-2xl border border-slate-200 bg-white p-5 transition duration-300 hover:-translate-y-0.5 hover:border-brand-200 hover:shadow-card">
                <span className="mt-0.5 grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-emerald-50 text-emerald-600 transition group-hover:bg-emerald-500 group-hover:text-white">
                  <CheckCircle2 className="h-5 w-5" />
                </span>
                <div>
                  <h3 className="font-semibold text-navy-900">{t}</h3>
                  <p className="mt-1 text-sm leading-relaxed text-slate-600">{d}</p>
                </div>
              </Reveal>
            ))}
          </ul>
        </div>
      </div>
    </section>
  )
}

function FinalCTA({ dash }) {
  return (
    <section className="relative isolate overflow-hidden bg-navy-950 py-32 text-white">
      <motion.img
        src={photo('cta-team')}
        alt=""
        loading="lazy"
        initial={{ scale: 1.1 }}
        whileInView={{ scale: 1 }}
        viewport={{ once: true }}
        transition={{ duration: 2, ease: EASE }}
        className="absolute inset-0 -z-10 h-full w-full object-cover opacity-45"
      />
      <div className="absolute inset-0 -z-10 bg-gradient-to-b from-navy-950 via-navy-950/70 to-navy-950" />
      <div className="relative mx-auto max-w-3xl px-4 text-center sm:px-6">
        <Reveal>
          <h2 className="text-5xl font-bold leading-[1.05] tracking-tight sm:text-6xl">
            Start with <span className="text-gradient">one resume.</span>
          </h2>
          <p className="mt-5 text-lg text-white/70">Free for students. See your first gap report today.</p>
          <div className="mt-10">
            <MLink to={dash || '/register'} whileHover={{ y: -2 }} whileTap={{ scale: 0.97 }} className="group inline-flex items-center gap-2 rounded-2xl bg-white px-7 py-4 font-semibold text-navy-900 shadow-[0_18px_50px_-12px_rgb(96_165_250/.7)] hover:bg-brand-50">
              {dash ? 'Go to dashboard' : 'Create your free account'}
              <ArrowRight className="h-4 w-4 transition group-hover:translate-x-1" />
            </MLink>
          </div>
        </Reveal>
      </div>
    </section>
  )
}

function Footer() {
  return (
    <footer className="border-t border-white/10 bg-navy-950 text-white/60">
      <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-4 px-4 py-10 text-sm sm:flex-row sm:px-6">
        <Logo light />
        <p className="text-center">© {new Date().getFullYear()} SkillBridge AI, a final-year BCA (AI/ML) project. Photos from Unsplash.</p>
        <div className="flex gap-6">
          <Link to="/login" className="transition hover:text-white">Log in</Link>
          <Link to="/register" className="transition hover:text-white">Register</Link>
        </div>
      </div>
    </footer>
  )
}

export default function Landing() {
  const { user } = useAuth()
  const { data, loading } = useApi('/public/stats')
  const [open, setOpen] = useState(false)
  const [scrolled, setScrolled] = useState(false)
  const { scrollY } = useScroll()
  useMotionValueEvent(scrollY, 'change', (y) => setScrolled(y > 24))
  const dash = user ? (user.role === 'admin' ? '/admin' : '/app') : null

  return (
    <div className="overflow-x-clip bg-white text-slate-800">
      <Nav dash={dash} scrolled={scrolled} open={open} setOpen={setOpen} />
      <Hero dash={dash} />
      <Stats data={data} loading={loading} />
      <Features />
      <HowItWorks />
      <Trust />
      <FinalCTA dash={dash} />
      <Footer />
    </div>
  )
}
