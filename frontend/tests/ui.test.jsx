import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { Badge, EmptyState, Pagination, ProgressBar, ScoreRing } from '../src/components/ui'
import { cap, initials, scoreTone } from '../src/utils/format'
import { errorMessage } from '../src/services/api'

describe('ProgressBar', () => {
  it('exposes clamped value to assistive tech', () => {
    render(<ProgressBar value={140} label="x" />)
    expect(screen.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '100')
    render(<ProgressBar value={-5} label="y" />)
    expect(screen.getAllByRole('progressbar')[1]).toHaveAttribute('aria-valuenow', '0')
  })
})
describe('ScoreRing', () => {
  it('labels the score', () => {
    render(<ScoreRing value={72.4} label="overall" />)
    expect(screen.getByRole('img')).toHaveAttribute('aria-label', 'overall: 72 out of 100')
  })
})
describe('EmptyState / Badge', () => {
  it('renders title, message, action', () => {
    render(<EmptyState title="Nothing" message="Add one" action={<button>Go</button>} />)
    expect(screen.getByText('Nothing')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Go' })).toBeInTheDocument()
    render(<Badge tone="red">hot</Badge>)
    expect(screen.getByText('hot')).toBeInTheDocument()
  })
})
describe('Pagination', () => {
  it('renders nothing for one page', () => {
    const { container } = render(<Pagination page={1} pages={1} onChange={() => {}} />)
    expect(container).toBeEmptyDOMElement()
  })
})
describe('format helpers', () => {
  it('maps scores to tones', () => {
    expect(scoreTone(80)).toBe('emerald'); expect(scoreTone(60)).toBe('brand'); expect(scoreTone(40)).toBe('amber'); expect(scoreTone(10)).toBe('red')
  })
  it('initials and cap', () => { expect(initials('Asha Rao Kumar')).toBe('AR'); expect(initials('')).toBe('?'); expect(cap('saved')).toBe('Saved') })
})
describe('errorMessage', () => {
  it('prefers API envelope', () => {
    expect(errorMessage({ response: { data: { error: { message: 'Nope', code: 'x' } } } })).toBe('Nope')
  })
  it('joins validation details', () => {
    const e = { response: { data: { error: { code: 'validation_error', message: 'bad', details: [{ field: 'email', message: 'invalid' }] } } } }
    expect(errorMessage(e)).toBe('email: invalid')
  })
  it('handles network errors and fallback', () => {
    expect(errorMessage({ code: 'ERR_NETWORK' })).toMatch(/Cannot reach the server/)
    expect(errorMessage({}, 'fb')).toBe('fb')
  })
})
