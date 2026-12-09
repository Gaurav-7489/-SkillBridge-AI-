import { useEffect, useRef } from 'react'
import { AlertTriangle, Inbox, Loader2, X } from 'lucide-react'

export const cx = (...c) => c.filter(Boolean).join(' ')

const BTN = {
  primary: 'bg-brand-600 text-white hover:bg-brand-700 shadow-sm shadow-brand-600/20',
  navy: 'bg-navy-900 text-white hover:bg-navy-800',
  secondary: 'bg-white text-slate-700 border border-slate-200 hover:bg-slate-50',
  ghost: 'text-slate-600 hover:bg-slate-100',
  danger: 'bg-red-600 text-white hover:bg-red-700',
  soft: 'bg-brand-50 text-brand-700 hover:bg-brand-100',
}
export function Button({ variant = 'primary', size = 'md', loading, icon: Icon, children, className, ...p }) {
  const sz = size === 'sm' ? 'px-3 py-1.5 text-xs' : size === 'lg' ? 'px-6 py-3 text-base' : 'px-4 py-2 text-sm'
  return (
    <button
      {...p}
      disabled={p.disabled || loading}
      className={cx('inline-flex items-center justify-center gap-2 rounded-xl font-medium transition active:scale-[.98] disabled:cursor-not-allowed disabled:opacity-50', sz, BTN[variant], className)}
    >
      {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : Icon ? <Icon className="h-4 w-4" /> : null}
      {children}
    </button>
  )
}

export const Card = ({ className, children, ...p }) => (
  <div {...p} className={cx('rounded-2xl border border-slate-200/70 bg-white p-5 shadow-card', className)}>{children}</div>
)

export function CardHeader({ title, subtitle, action, icon: Icon }) {
  return (
    <div className="mb-4 flex items-start justify-between gap-3">
      <div className="flex items-start gap-3">
        {Icon && <span className="mt-0.5 grid h-8 w-8 place-items-center rounded-lg bg-brand-50 text-brand-600"><Icon className="h-4 w-4" /></span>}
        <div>
          <h3 className="font-semibold text-navy-900">{title}</h3>
          {subtitle && <p className="text-sm text-slate-500">{subtitle}</p>}
        </div>
      </div>
      {action}
    </div>
  )
}

export function PageHeader({ title, subtitle, actions }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-navy-900">{title}</h1>
        {subtitle && <p className="mt-1 max-w-2xl text-sm text-slate-500">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
    </div>
  )
}

const TONES = {
  slate: 'bg-slate-100 text-slate-700', brand: 'bg-brand-50 text-brand-700', emerald: 'bg-emerald-50 text-emerald-700',
  amber: 'bg-amber-50 text-amber-700', red: 'bg-red-50 text-red-700', violet: 'bg-violet-50 text-violet-700',
}
export const Badge = ({ tone = 'slate', children, className }) => (
  <span className={cx('inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium', TONES[tone], className)}>{children}</span>
)

export const Label = ({ children, htmlFor, hint }) => (
  <label htmlFor={htmlFor} className="mb-1.5 block text-sm font-medium text-slate-700">
    {children} {hint && <span className="font-normal text-slate-400">{hint}</span>}
  </label>
)
const FIELD = 'w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm text-slate-800 placeholder:text-slate-400 transition focus:border-brand-500 focus:outline-none focus:ring-4 focus:ring-brand-100 disabled:bg-slate-50'

export function Field({ label, error, hint, id, children }) {
  return (
    <div>
      {label && <Label htmlFor={id} hint={hint}>{label}</Label>}
      {children}
      {error && <p role="alert" className="mt-1 text-xs text-red-600">{error}</p>}
    </div>
  )
}
export const Input = ({ label, error, hint, id, className, ...p }) => (
  <Field label={label} error={error} hint={hint} id={id}>
    <input id={id} {...p} aria-invalid={!!error} className={cx(FIELD, error && 'border-red-400', className)} />
  </Field>
)
export const Textarea = ({ label, error, hint, id, className, ...p }) => (
  <Field label={label} error={error} hint={hint} id={id}>
    <textarea id={id} {...p} aria-invalid={!!error} className={cx(FIELD, 'min-h-24', className)} />
  </Field>
)
export const Select = ({ label, error, id, children, className, ...p }) => (
  <Field label={label} error={error} id={id}>
    <select id={id} {...p} className={cx(FIELD, 'pr-8', className)}>{children}</select>
  </Field>
)

export const Skeleton = ({ className }) => <div className={cx('skeleton h-4 w-full', className)} aria-hidden="true" />
export function CardSkeleton({ rows = 3 }) {
  return (
    <Card aria-busy="true" aria-label="Loading">
      <Skeleton className="mb-4 h-5 w-1/3" />
      {Array.from({ length: rows }).map((_, i) => <Skeleton key={i} className="mb-2.5 h-3.5" style={{ width: `${90 - i * 12}%` }} />)}
    </Card>
  )
}
export const Spinner = ({ label = 'Loading' }) => (
  <div role="status" className="flex items-center justify-center gap-2 p-10 text-sm text-slate-500"><Loader2 className="h-5 w-5 animate-spin text-brand-600" />{label}…</div>
)

export function EmptyState({ icon: Icon = Inbox, title, message, action }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-slate-300 bg-white/60 px-6 py-12 text-center">
      <span className="mb-3 grid h-12 w-12 place-items-center rounded-2xl bg-brand-50 text-brand-600"><Icon className="h-6 w-6" /></span>
      <h3 className="font-semibold text-navy-900">{title}</h3>
      {message && <p className="mt-1 max-w-sm text-sm text-slate-500">{message}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  )
}

export function ErrorState({ message, onRetry }) {
  return (
    <div role="alert" className="flex flex-col items-center rounded-2xl border border-red-200 bg-red-50/60 px-6 py-10 text-center">
      <AlertTriangle className="mb-2 h-8 w-8 text-red-500" />
      <p className="max-w-md text-sm text-red-800">{message}</p>
      {onRetry && <Button variant="secondary" size="sm" className="mt-4" onClick={onRetry}>Try again</Button>}
    </div>
  )
}

export function ProgressBar({ value = 0, tone = 'brand', className, label }) {
  const v = Math.max(0, Math.min(100, value))
  const color = { brand: 'bg-brand-600', emerald: 'bg-emerald-500', amber: 'bg-amber-500', red: 'bg-red-500', violet: 'bg-violet-500' }[tone]
  return (
    <div className={cx('h-2 w-full overflow-hidden rounded-full bg-slate-100', className)} role="progressbar" aria-valuenow={Math.round(v)} aria-valuemin={0} aria-valuemax={100} aria-label={label}>
      <div className={cx('h-full rounded-full transition-all duration-700', color)} style={{ width: `${v}%` }} />
    </div>
  )
}

export function StatCard({ icon: Icon, label, value, hint, tone = 'brand' }) {
  const t = { brand: 'bg-brand-50 text-brand-600', emerald: 'bg-emerald-50 text-emerald-600', amber: 'bg-amber-50 text-amber-600', violet: 'bg-violet-50 text-violet-600' }[tone]
  return (
    <Card className="flex items-center gap-4">
      <span className={cx('grid h-11 w-11 shrink-0 place-items-center rounded-xl', t)}><Icon className="h-5 w-5" /></span>
      <div className="min-w-0">
        <p className="truncate text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p>
        <p className="text-2xl font-bold text-navy-900">{value}</p>
        {hint && <p className="truncate text-xs text-slate-400">{hint}</p>}
      </div>
    </Card>
  )
}

export function Modal({ open, onClose, title, children, footer, wide }) {
  const ref = useRef(null)
  useEffect(() => {
    if (!open) return
    const onKey = (e) => e.key === 'Escape' && onClose()
    document.addEventListener('keydown', onKey)
    ref.current?.focus()
    return () => document.removeEventListener('keydown', onKey)
  }, [open, onClose])
  if (!open) return null
  return (
    <div className="fixed inset-0 z-50 grid place-items-center overflow-y-auto bg-navy-950/50 p-4 backdrop-blur-sm" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div ref={ref} tabIndex={-1} role="dialog" aria-modal="true" aria-label={title} className={cx('w-full animate-pop rounded-2xl bg-white p-6 shadow-pop outline-none', wide ? 'max-w-2xl' : 'max-w-md')}>
        <div className="mb-4 flex items-start justify-between gap-4">
          <h2 className="text-lg font-semibold text-navy-900">{title}</h2>
          <button onClick={onClose} aria-label="Close dialog" className="rounded-lg p-1 text-slate-400 hover:bg-slate-100"><X className="h-5 w-5" /></button>
        </div>
        {children}
        {footer && <div className="mt-6 flex justify-end gap-2">{footer}</div>}
      </div>
    </div>
  )
}

export function ConfirmDialog({ open, title, message, confirmLabel = 'Confirm', danger, loading, onConfirm, onClose }) {
  return (
    <Modal open={open} onClose={onClose} title={title}
      footer={<><Button variant="secondary" onClick={onClose}>Cancel</Button><Button variant={danger ? 'danger' : 'primary'} loading={loading} onClick={onConfirm}>{confirmLabel}</Button></>}>
      <p className="text-sm text-slate-600">{message}</p>
    </Modal>
  )
}

export function Tabs({ tabs, value, onChange }) {
  return (
    <div role="tablist" className="inline-flex flex-wrap gap-1 rounded-xl bg-slate-100 p-1">
      {tabs.map((t) => (
        <button key={t.id} role="tab" aria-selected={value === t.id} onClick={() => onChange(t.id)}
          className={cx('rounded-lg px-3.5 py-1.5 text-sm font-medium transition', value === t.id ? 'bg-white text-navy-900 shadow-sm' : 'text-slate-500 hover:text-slate-800')}>
          {t.label}{t.count != null && <span className="ml-1.5 text-xs text-slate-400">{t.count}</span>}
        </button>
      ))}
    </div>
  )
}

export function Pagination({ page, pages, onChange }) {
  if (pages <= 1) return null
  return (
    <nav className="mt-6 flex items-center justify-center gap-2" aria-label="Pagination">
      <Button variant="secondary" size="sm" disabled={page <= 1} onClick={() => onChange(page - 1)}>Previous</Button>
      <span className="text-sm text-slate-500">Page {page} of {pages}</span>
      <Button variant="secondary" size="sm" disabled={page >= pages} onClick={() => onChange(page + 1)}>Next</Button>
    </nav>
  )
}

/** Circular score gauge */
export function ScoreRing({ value = 0, size = 112, label, tone }) {
  const v = Math.max(0, Math.min(100, value))
  const r = (size - 14) / 2
  const c = 2 * Math.PI * r
  const color = tone || (v >= 75 ? '#10b981' : v >= 55 ? '#2563eb' : v >= 35 ? '#f59e0b' : '#ef4444')
  return (
    <div className="relative grid place-items-center" style={{ width: size, height: size }} role="img" aria-label={`${label || 'Score'}: ${Math.round(v)} out of 100`}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="#e2e8f0" strokeWidth="9" />
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={color} strokeWidth="9" strokeLinecap="round" strokeDasharray={c} strokeDashoffset={c * (1 - v / 100)} style={{ transition: 'stroke-dashoffset .8s ease' }} />
      </svg>
      <div className="absolute text-center">
        <div className="text-2xl font-bold text-navy-900">{Math.round(v)}</div>
        {label && <div className="text-[10px] uppercase tracking-wide text-slate-500">{label}</div>}
      </div>
    </div>
  )
}

export const Logo = ({ light }) => (
  <span className="inline-flex items-center gap-2 font-bold tracking-tight">
    <span className={cx('grid h-8 w-8 place-items-center rounded-lg', light ? 'bg-white/10 ring-1 ring-white/25 backdrop-blur' : 'bg-navy-900')}>
      <svg viewBox="0 0 32 32" className="h-5 w-5"><path d="M6 21c4 0 5-10 10-10s6 10 10 10" fill="none" stroke="#60a5fa" strokeWidth="3" strokeLinecap="round" /><circle cx="16" cy="11" r="2.4" fill="#fff" /></svg>
    </span>
    <span className={light ? 'text-white' : 'text-navy-900'}>SkillBridge<span className={light ? 'text-brand-300' : 'text-brand-500'}> AI</span></span>
  </span>
)

export const CHART_COLORS = { brand: '#2563eb', navy: '#0b1f4d', sky: '#60a5fa', green: '#10b981', amber: '#f59e0b', red: '#ef4444', violet: '#8b5cf6', grid: '#e2e8f0' }
