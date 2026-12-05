import { useEffect, useRef, useState } from 'react'
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import {
  BarChart3, Bell, Briefcase, ChevronDown, ClipboardList, FileText, GraduationCap, LayoutDashboard, LogOut, Map,
  Menu, MessageSquare, PanelLeftClose, PanelLeftOpen, Sparkles, Target, Users, Wrench, X, BookOpen, HelpCircle, Flag, Library, Settings,
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import ProfileAvatar from '../components/ProfileAvatar'
import { Logo, cx } from '../components/ui'
import useApi from '../hooks/useApi'
import api from '../services/api'
import { timeAgo } from '../utils/format'

const STUDENT_NAV = [
  { to: '/app', label: 'Dashboard', icon: LayoutDashboard, end: true },
  { to: '/app/resumes', label: 'Resume Analyzer', icon: FileText },
  { to: '/app/jobs', label: 'Job Matching', icon: Briefcase },
  { to: '/app/skill-gap', label: 'Skill Gap', icon: Target },
  { to: '/app/roadmaps', label: 'Learning Roadmap', icon: Map },
  { to: '/app/interviews', label: 'Mock Interviews', icon: MessageSquare },
  { to: '/app/improve', label: 'Resume Improver', icon: Wrench },
  { to: '/app/applications', label: 'Applications', icon: ClipboardList },
  { to: '/app/analytics', label: 'Career Readiness', icon: BarChart3 },
]
const ADMIN_NAV = [
  { to: '/admin', label: 'Overview', icon: LayoutDashboard, end: true },
  { to: '/admin/users', label: 'Students', icon: Users },
  { to: '/admin/jobs', label: 'Job Listings', icon: Briefcase },
  { to: '/admin/skills', label: 'Skills', icon: Sparkles },
  { to: '/admin/resources', label: 'Learning Resources', icon: Library },
  { to: '/admin/questions', label: 'Interview Questions', icon: HelpCircle },
  { to: '/admin/reports', label: 'Reported Content', icon: Flag },
]

function useClickOutside(ref, cb) {
  useEffect(() => {
    const h = (e) => ref.current && !ref.current.contains(e.target) && cb()
    document.addEventListener('mousedown', h)
    return () => document.removeEventListener('mousedown', h)
  }, [ref, cb])
}

function Notifications() {
  const [open, setOpen] = useState(false)
  const ref = useRef(null)
  const nav = useNavigate()
  useClickOutside(ref, () => setOpen(false))
  const { data, reload } = useApi('/notifications')
  useEffect(() => { const t = setInterval(reload, 60000); return () => clearInterval(t) }, [reload])
  const unread = data?.unread || 0
  const go = async (n) => {
    if (!n.is_read) await api.put(`/notifications/${n.id}/read`)
    setOpen(false); reload()
    if (n.link) nav(n.link)
  }
  return (
    <div className="relative" ref={ref}>
      <button onClick={() => { setOpen(!open); if (!open) reload() }} aria-label={`Notifications${unread ? `, ${unread} unread` : ''}`} className="relative rounded-xl p-2 text-slate-500 hover:bg-slate-100">
        <Bell className="h-5 w-5" />
        {unread > 0 && <span className="absolute right-1 top-1 grid h-4 min-w-4 place-items-center rounded-full bg-red-500 px-1 text-[10px] font-bold text-white">{unread}</span>}
      </button>
      {open && (
        <div className="absolute right-0 z-40 mt-2 w-80 animate-pop overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-pop">
          <div className="flex items-center justify-between border-b border-slate-100 px-4 py-3">
            <span className="font-semibold text-navy-900">Notifications</span>
            {unread > 0 && <button className="text-xs font-medium text-brand-600" onClick={async () => { await api.put('/notifications/read-all'); reload() }}>Mark all read</button>}
          </div>
          <ul className="max-h-80 overflow-y-auto">
            {!data?.items?.length && <li className="p-6 text-center text-sm text-slate-500">You're all caught up.</li>}
            {data?.items?.map((n) => (
              <li key={n.id}>
                <button onClick={() => go(n)} className={cx('flex w-full gap-3 px-4 py-3 text-left hover:bg-slate-50', !n.is_read && 'bg-brand-50/50')}>
                  <span className={cx('mt-1.5 h-2 w-2 shrink-0 rounded-full', n.is_read ? 'bg-transparent' : 'bg-brand-500')} />
                  <span className="min-w-0">
                    <span className="block text-sm font-medium text-slate-800">{n.title}</span>
                    {n.message && <span className="block truncate text-xs text-slate-500">{n.message}</span>}
                    <span className="text-[11px] text-slate-400">{timeAgo(n.created_at)}</span>
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}

function ProfileMenu() {
  const { user, logout } = useAuth()
  const [open, setOpen] = useState(false)
  const ref = useRef(null)
  const nav = useNavigate()
  useClickOutside(ref, () => setOpen(false))
  return (
    <div className="relative" ref={ref}>
      <button onClick={() => setOpen(!open)} aria-haspopup="menu" aria-expanded={open} className="flex items-center gap-2 rounded-xl p-1.5 pr-2.5 hover:bg-slate-100">
        <ProfileAvatar user={user} version={user?.pic} />
        <span className="hidden text-left sm:block">
          <span className="block max-w-32 truncate text-sm font-medium leading-tight text-navy-900">{user?.full_name}</span>
          <span className="block text-[11px] capitalize leading-tight text-slate-500">{user?.role}</span>
        </span>
        <ChevronDown className="h-4 w-4 text-slate-400" />
      </button>
      {open && (
        <div role="menu" className="absolute right-0 z-40 mt-2 w-56 animate-pop overflow-hidden rounded-2xl border border-slate-200 bg-white py-1 shadow-pop">
          <div className="border-b border-slate-100 px-4 py-3"><p className="truncate text-sm font-medium text-navy-900">{user?.full_name}</p><p className="truncate text-xs text-slate-500">{user?.email}</p></div>
          {user?.role === 'student' && <Link role="menuitem" to="/app/profile" onClick={() => setOpen(false)} className="flex items-center gap-2 px-4 py-2.5 text-sm text-slate-700 hover:bg-slate-50"><Settings className="h-4 w-4" />Profile & settings</Link>}
          <button role="menuitem" onClick={async () => { await logout(); nav('/') }} className="flex w-full items-center gap-2 px-4 py-2.5 text-sm text-red-600 hover:bg-red-50"><LogOut className="h-4 w-4" />Sign out</button>
        </div>
      )}
    </div>
  )
}

export default function AppLayout({ admin }) {
  const [collapsed, setCollapsed] = useState(() => localStorage.getItem('sb_collapsed') === '1')
  const [mobile, setMobile] = useState(false)
  const loc = useLocation()
  const nav = admin ? ADMIN_NAV : STUDENT_NAV
  useEffect(() => setMobile(false), [loc.pathname])
  useEffect(() => { localStorage.setItem('sb_collapsed', collapsed ? '1' : '0') }, [collapsed])

  const Sidebar = ({ compact }) => (
    <div className="flex h-full flex-col bg-navy-900 text-slate-300">
      <div className={cx('flex h-16 items-center border-b border-white/10', compact ? 'justify-center' : 'px-5')}>
        <Link to={admin ? '/admin' : '/app'} aria-label="SkillBridge AI home">{compact ? <span className="grid h-9 w-9 place-items-center rounded-lg bg-white/10"><svg viewBox="0 0 32 32" className="h-5 w-5"><path d="M6 21c4 0 5-10 10-10s6 10 10 10" fill="none" stroke="#60a5fa" strokeWidth="3" strokeLinecap="round" /><circle cx="16" cy="11" r="2.4" fill="#fff" /></svg></span> : <Logo light />}</Link>
      </div>
      {admin && !compact && <p className="px-5 pb-1 pt-4 text-[11px] font-semibold uppercase tracking-wider text-brand-300">Administration</p>}
      <nav className="flex-1 space-y-1 overflow-y-auto p-3" aria-label="Main">
        {nav.map(({ to, label, icon: Icon, end }) => (
          <NavLink key={to} to={to} end={end} title={compact ? label : undefined}
            className={({ isActive }) => cx('group flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition', compact && 'justify-center', isActive ? 'bg-brand-600 text-white shadow-lg shadow-brand-600/30' : 'hover:bg-white/10 hover:text-white')}>
            <Icon className="h-[18px] w-[18px] shrink-0" />{!compact && label}
          </NavLink>
        ))}
      </nav>
      {!compact && !admin && (
        <div className="m-3 rounded-2xl bg-white/5 p-4 text-xs leading-relaxed text-slate-400">
          <GraduationCap className="mb-2 h-5 w-5 text-brand-300" />Scores are practice signals based on your resume and answers — not hiring predictions.
        </div>
      )}
    </div>
  )

  return (
    <div className="min-h-screen">
      <aside className={cx('fixed inset-y-0 left-0 z-30 hidden transition-[width] duration-200 lg:block', collapsed ? 'w-[72px]' : 'w-64')}><Sidebar compact={collapsed} /></aside>
      {mobile && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <div className="absolute inset-0 bg-navy-950/60" onClick={() => setMobile(false)} />
          <aside className="absolute inset-y-0 left-0 w-72 animate-pop"><Sidebar /></aside>
          <button onClick={() => setMobile(false)} aria-label="Close menu" className="absolute right-4 top-4 rounded-full bg-white p-2"><X className="h-5 w-5" /></button>
        </div>
      )}
      <div className={cx('transition-[padding] duration-200', collapsed ? 'lg:pl-[72px]' : 'lg:pl-64')}>
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between gap-3 border-b border-slate-200/70 bg-white/85 px-4 backdrop-blur sm:px-6">
          <div className="flex items-center gap-2">
            <button onClick={() => setMobile(true)} aria-label="Open menu" className="rounded-xl p-2 text-slate-600 hover:bg-slate-100 lg:hidden"><Menu className="h-5 w-5" /></button>
            <button onClick={() => setCollapsed(!collapsed)} aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'} className="hidden rounded-xl p-2 text-slate-500 hover:bg-slate-100 lg:block">{collapsed ? <PanelLeftOpen className="h-5 w-5" /> : <PanelLeftClose className="h-5 w-5" />}</button>
          </div>
          <div className="flex items-center gap-1"><Notifications /><ProfileMenu /></div>
        </header>
        <main className="mx-auto max-w-7xl p-4 sm:p-6 lg:p-8"><Outlet /></main>
      </div>
    </div>
  )
}
