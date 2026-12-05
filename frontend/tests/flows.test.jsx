import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { RequireAuth } from '../src/components/Guards'
import { LoginPage } from '../src/pages/AuthPages'

const auth = { user: null, loading: false, login: vi.fn() }
vi.mock('../src/context/AuthContext', () => ({ useAuth: () => auth, AuthProvider: ({ children }) => children }))
vi.mock('../src/context/ToastContext', () => ({ useToast: () => ({ success: vi.fn(), error: vi.fn() }) }))

const tree = (initial) => (
  <MemoryRouter initialEntries={[initial]}>
    <Routes>
      <Route path="/login" element={<div>login page</div>} />
      <Route element={<RequireAuth />}><Route path="/app" element={<div>student area</div>} /></Route>
      <Route element={<RequireAuth role="admin" />}><Route path="/admin" element={<div>admin area</div>} /></Route>
      <Route path="/signin" element={<LoginPage />} />
    </Routes>
  </MemoryRouter>
)
beforeEach(() => { auth.user = null; auth.loading = false; auth.login = vi.fn() })

describe('route guards', () => {
  it('redirects guests to login', () => { render(tree('/app')); expect(screen.getByText('login page')).toBeInTheDocument() })
  it('lets a student in', () => { auth.user = { role: 'student' }; render(tree('/app')); expect(screen.getByText('student area')).toBeInTheDocument() })
  it('keeps students out of admin', () => { auth.user = { role: 'student' }; render(tree('/admin')); expect(screen.getByText('student area')).toBeInTheDocument() })
  it('sends admins to admin area', () => { auth.user = { role: 'admin' }; render(tree('/app')); expect(screen.getByText('admin area')).toBeInTheDocument() })
  it('shows a spinner while loading', () => { auth.loading = true; render(tree('/app')); expect(screen.queryByText('login page')).toBeNull() })
})

describe('LoginPage', () => {
  it('validates before calling the API', async () => {
    render(tree('/signin'))
    await userEvent.type(screen.getByLabelText(/email/i), 'not-an-email')
    await userEvent.click(screen.getByRole('button', { name: /sign in/i }))
    expect(await screen.findByText(/valid email/i)).toBeInTheDocument()
    expect(screen.getByText(/enter your password/i)).toBeInTheDocument()
    expect(auth.login).not.toHaveBeenCalled()
  })
  it('submits credentials and shows server errors', async () => {
    auth.login = vi.fn().mockRejectedValue({ response: { data: { error: { message: 'Invalid email or password' } } } })
    render(tree('/signin'))
    await userEvent.type(screen.getByLabelText(/email/i), 'a@b.co')
    await userEvent.type(screen.getByLabelText(/^password/i), 'secret123')
    await userEvent.click(screen.getByRole('button', { name: /sign in/i }))
    await waitFor(() => expect(auth.login).toHaveBeenCalledWith('a@b.co', 'secret123'))
    expect(await screen.findByText('Invalid email or password')).toBeInTheDocument()
  })
})
