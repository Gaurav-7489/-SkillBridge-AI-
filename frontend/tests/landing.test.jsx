import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeAll, describe, expect, it, vi } from 'vitest'

vi.mock('../src/context/AuthContext', () => ({ useAuth: () => ({ user: null }) }))
vi.mock('../src/hooks/useApi', () => ({ default: () => ({ data: null, loading: false }) }))

import Landing from '../src/pages/Landing'
import { CountUp } from '../src/components/motion'

beforeAll(() => {
  // jsdom has no IntersectionObserver or matchMedia; framer-motion and the reveal helpers need both.
  // Report every observed element as visible straight away so in-view animations run.
  class IO { constructor(cb) { this.cb = cb } observe(el) { this.cb([{ isIntersecting: true, intersectionRatio: 1, target: el }], this) } unobserve() {} disconnect() {} takeRecords() { return [] } }
  window.IntersectionObserver = IO
  window.matchMedia = window.matchMedia || ((q) => ({ matches: false, media: q, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} }))
})

describe('Landing page', () => {
  it('shows the headline and guest calls to action', () => {
    render(<MemoryRouter><Landing /></MemoryRouter>)
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Close the gap between your skills and the job you want.')
    expect(screen.getAllByRole('link', { name: /Analyse my resume|Create your free account/ }).length).toBeGreaterThan(0)
    expect(screen.getAllByRole('link', { name: 'Log in' }).length).toBeGreaterThan(0)
  })

  it('hides the statistics band when the API returned no numbers', () => {
    render(<MemoryRouter><Landing /></MemoryRouter>)
    expect(screen.queryByLabelText('Platform statistics')).toBeNull()
  })

  it('CountUp counts up to the final value once visible', async () => {
    render(<CountUp value={1234} duration={0.2} />)
    await waitFor(() => expect(screen.getByText('1,234')).toBeInTheDocument(), { timeout: 3000 })
  })
})
