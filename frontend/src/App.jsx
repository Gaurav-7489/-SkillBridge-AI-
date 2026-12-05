import { Navigate, Route, Routes } from 'react-router-dom'
import { GuestOnly, RequireAuth } from './components/Guards'
import AppLayout from './layouts/AppLayout'
import Landing from './pages/Landing'
import { ForgotPasswordPage, LoginPage, RegisterPage, ResetPasswordPage } from './pages/AuthPages'
import Dashboard from './pages/Dashboard'
import Profile from './pages/Profile'
import { ResumeDetail, Resumes } from './pages/Resumes'
import { JobDetail, Jobs } from './pages/Jobs'
import SkillGap from './pages/SkillGap'
import Roadmaps from './pages/Roadmaps'
import { InterviewSession, Interviews } from './pages/Interviews'
import Improver from './pages/Improver'
import Applications from './pages/Applications'
import Analytics from './pages/Analytics'
import { AdminJobs, AdminOverview, AdminQuestions, AdminReports, AdminResources, AdminSkills, AdminUsers } from './pages/admin/AdminPages'

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route element={<GuestOnly />}>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/forgot-password" element={<ForgotPasswordPage />} />
        <Route path="/reset-password" element={<ResetPasswordPage />} />
      </Route>

      <Route element={<RequireAuth />}>
        <Route path="/app" element={<AppLayout />}>
          <Route index element={<Dashboard />} />
          <Route path="profile" element={<Profile />} />
          <Route path="resumes" element={<Resumes />} />
          <Route path="resumes/:id" element={<ResumeDetail />} />
          <Route path="jobs" element={<Jobs />} />
          <Route path="jobs/:id" element={<JobDetail />} />
          <Route path="skill-gap" element={<SkillGap />} />
          <Route path="roadmaps" element={<Roadmaps />} />
          <Route path="interviews" element={<Interviews />} />
          <Route path="interviews/:id" element={<InterviewSession />} />
          <Route path="improve" element={<Improver />} />
          <Route path="applications" element={<Applications />} />
          <Route path="analytics" element={<Analytics />} />
        </Route>
      </Route>

      <Route element={<RequireAuth role="admin" />}>
        <Route path="/admin" element={<AppLayout admin />}>
          <Route index element={<AdminOverview />} />
          <Route path="users" element={<AdminUsers />} />
          <Route path="jobs" element={<AdminJobs />} />
          <Route path="skills" element={<AdminSkills />} />
          <Route path="resources" element={<AdminResources />} />
          <Route path="questions" element={<AdminQuestions />} />
          <Route path="reports" element={<AdminReports />} />
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
