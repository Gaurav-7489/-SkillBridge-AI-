import { useState } from 'react'
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom'
import { motion } from 'framer-motion'
import { CheckCircle2, Eye, EyeOff } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import api, { errorMessage } from '../services/api'
import { Button, Input, Logo } from '../components/ui'

export function AuthShell({ title, subtitle, children, footer }) {
  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <div className="relative hidden overflow-hidden bg-navy-950 text-white lg:flex lg:flex-col lg:justify-between">
        <motion.img
          src="/images/landing/step-target.jpg"
          alt=""
          initial={{ scale: 1.12 }}
          animate={{ scale: 1 }}
          transition={{ duration: 2, ease: [0.22, 1, 0.36, 1] }}
          className="absolute inset-0 h-full w-full object-cover opacity-60"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-navy-950 via-navy-950/70 to-navy-950/30" />
        <div className="relative p-12"><Link to="/" className="inline-block"><Logo light /></Link></div>
        <motion.div
          initial={{ opacity: 0, y: 24 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8, delay: 0.3, ease: [0.22, 1, 0.36, 1] }}
          className="relative max-w-md p-12"
        >
          <h2 className="text-4xl font-bold leading-[1.08] tracking-tight">Turn your resume into a <span className="text-gradient">career plan.</span></h2>
          <ul className="mt-8 space-y-3">
            {['Skills from your own resume, nothing invented', 'Match scores with the reasons shown', 'Roadmaps from a curated resource catalogue'].map((t) => (
              <li key={t} className="flex items-center gap-3 rounded-2xl border border-white/15 bg-white/10 px-4 py-3 text-sm text-white/90 backdrop-blur"><CheckCircle2 className="h-5 w-5 shrink-0 text-brand-300" />{t}</li>
            ))}
          </ul>
        </motion.div>
        <p className="relative p-12 pt-0 text-xs text-white/50">Practice scores are guidance, not hiring predictions.</p>
      </div>
      <div className="flex items-center justify-center p-6 sm:p-12">
        <div className="w-full max-w-md animate-[fade-up_.4s_ease-out_both]">
          <Link to="/" className="mb-8 inline-block lg:hidden"><Logo /></Link>
          <h1 className="text-2xl font-bold text-navy-900">{title}</h1>
          <p className="mb-6 mt-1 text-sm text-slate-500">{subtitle}</p>
          {children}
          <div className="mt-6 text-center text-sm text-slate-500">{footer}</div>
        </div>
      </div>
    </div>
  )
}

function PasswordInput(props) {
  const [show, setShow] = useState(false)
  return (
    <div className="relative">
      <Input {...props} type={show ? 'text' : 'password'} />
      <button type="button" onClick={() => setShow(!show)} aria-label={show ? 'Hide password' : 'Show password'} className="absolute right-3 top-[34px] text-slate-400 hover:text-slate-600">
        {show ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
      </button>
    </div>
  )
}

const EMAIL_RX = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/

export function LoginPage() {
  const { login } = useAuth()
  const nav = useNavigate()
  const loc = useLocation()
  const [f, setF] = useState({ email: '', password: '' })
  const [errs, setErrs] = useState({})
  const [busy, setBusy] = useState(false)
  const [serverErr, setServerErr] = useState('')

  const submit = async (e) => {
    e.preventDefault()
    const er = {}
    if (!EMAIL_RX.test(f.email)) er.email = 'Enter a valid email address'
    if (!f.password) er.password = 'Enter your password'
    setErrs(er)
    if (Object.keys(er).length) return
    setBusy(true); setServerErr('')
    try {
      const u = await login(f.email, f.password)
      nav(u.role === 'admin' ? '/admin' : loc.state?.from?.startsWith('/app') ? loc.state.from : '/app', { replace: true })
    } catch (err) { setServerErr(errorMessage(err)) } finally { setBusy(false) }
  }
  return (
    <AuthShell title="Welcome back" subtitle="Sign in to continue your career journey."
      footer={<>New to SkillBridge? <Link className="font-medium text-brand-600" to="/register">Create an account</Link></>}>
      <form onSubmit={submit} className="space-y-4" noValidate>
        {serverErr && <div role="alert" className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{serverErr}</div>}
        <Input id="email" label="Email" type="email" autoComplete="email" value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} error={errs.email} placeholder="you@example.com" />
        <PasswordInput id="password" label="Password" autoComplete="current-password" value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} error={errs.password} />
        <div className="text-right"><Link to="/forgot-password" className="text-sm font-medium text-brand-600">Forgot password?</Link></div>
        <Button type="submit" loading={busy} className="w-full" size="lg">Sign in</Button>
      </form>
    </AuthShell>
  )
}

export function RegisterPage() {
  const { register } = useAuth()
  const nav = useNavigate()
  const [f, setF] = useState({ full_name: '', email: '', password: '' })
  const [errs, setErrs] = useState({})
  const [busy, setBusy] = useState(false)
  const [serverErr, setServerErr] = useState('')
  const submit = async (e) => {
    e.preventDefault()
    const er = {}
    if (f.full_name.trim().length < 2) er.full_name = 'Enter your full name'
    if (!EMAIL_RX.test(f.email)) er.email = 'Enter a valid email address'
    if (f.password.length < 8 || !/[A-Za-z]/.test(f.password) || !/\d/.test(f.password)) er.password = 'At least 8 characters, with a letter and a number'
    setErrs(er)
    if (Object.keys(er).length) return
    setBusy(true); setServerErr('')
    try { await register(f.full_name, f.email, f.password); nav('/app', { replace: true }) }
    catch (err) { setServerErr(errorMessage(err)) } finally { setBusy(false) }
  }
  return (
    <AuthShell title="Create your account" subtitle="Free for students. Start by uploading your resume."
      footer={<>Already registered? <Link className="font-medium text-brand-600" to="/login">Sign in</Link></>}>
      <form onSubmit={submit} className="space-y-4" noValidate>
        {serverErr && <div role="alert" className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{serverErr}</div>}
        <Input id="name" label="Full name" autoComplete="name" value={f.full_name} onChange={(e) => setF({ ...f, full_name: e.target.value })} error={errs.full_name} />
        <Input id="email" label="Email" type="email" autoComplete="email" value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} error={errs.email} />
        <PasswordInput id="password" label="Password" autoComplete="new-password" value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} error={errs.password} />
        <Button type="submit" loading={busy} className="w-full" size="lg">Create account</Button>
      </form>
    </AuthShell>
  )
}

export function ForgotPasswordPage() {
  const toast = useToast()
  const [email, setEmail] = useState('')
  const [busy, setBusy] = useState(false)
  const [done, setDone] = useState(null)
  const submit = async (e) => {
    e.preventDefault()
    if (!EMAIL_RX.test(email)) return toast.error('Enter a valid email address')
    setBusy(true)
    try { const { data } = await api.post('/auth/forgot-password', { email }); setDone(data) }
    catch (err) { toast.error(errorMessage(err)) } finally { setBusy(false) }
  }
  return (
    <AuthShell title="Forgot your password?" subtitle="We'll email you a link to set a new one." footer={<Link className="font-medium text-brand-600" to="/login">Back to sign in</Link>}>
      {done ? (
        <div className="space-y-3 rounded-2xl border border-emerald-200 bg-emerald-50 p-5 text-sm text-emerald-900">
          <p>{done.message}</p>
          {done.dev_reset_token && <p className="break-all rounded-lg bg-white p-3 text-xs">Development mode — <Link className="font-medium text-brand-600 underline" to={`/reset-password?token=${done.dev_reset_token}`}>open reset link</Link></p>}
        </div>
      ) : (
        <form onSubmit={submit} className="space-y-4" noValidate>
          <Input id="email" label="Email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
          <Button type="submit" loading={busy} className="w-full" size="lg">Send reset link</Button>
        </form>
      )}
    </AuthShell>
  )
}

export function ResetPasswordPage() {
  const [sp] = useSearchParams()
  const nav = useNavigate()
  const toast = useToast()
  const [pw, setPw] = useState('')
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')
  const submit = async (e) => {
    e.preventDefault()
    if (pw.length < 8 || !/[A-Za-z]/.test(pw) || !/\d/.test(pw)) return setErr('At least 8 characters, with a letter and a number')
    setBusy(true); setErr('')
    try { await api.post('/auth/reset-password', { token: sp.get('token') || '', new_password: pw }); toast.success('Password updated. Please sign in.'); nav('/login') }
    catch (e2) { setErr(errorMessage(e2)) } finally { setBusy(false) }
  }
  return (
    <AuthShell title="Set a new password" subtitle="Choose a strong password you don't use elsewhere." footer={<Link className="font-medium text-brand-600" to="/login">Back to sign in</Link>}>
      <form onSubmit={submit} className="space-y-4" noValidate>
        <PasswordInput id="pw" label="New password" value={pw} onChange={(e) => setPw(e.target.value)} error={err} autoComplete="new-password" />
        <Button type="submit" loading={busy} className="w-full" size="lg" disabled={!sp.get('token')}>Update password</Button>
        {!sp.get('token') && <p className="text-xs text-red-600">This link is missing its reset token.</p>}
      </form>
    </AuthShell>
  )
}
