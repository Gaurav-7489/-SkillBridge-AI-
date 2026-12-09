import { useEffect, useRef, useState } from 'react'
import { animate, motion, useInView, useReducedMotion } from 'framer-motion'
import { cx } from './ui'

export const EASE = [0.22, 1, 0.36, 1]

/** Fades and rises the child into view once. */
export function Reveal({ children, delay = 0, y = 28, className, as = 'div' }) {
  const reduce = useReducedMotion()
  const Tag = motion[as] ?? motion.div
  return (
    <Tag
      className={className}
      initial={reduce ? false : { opacity: 0, y }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: '-60px' }}
      transition={{ duration: 0.8, delay, ease: EASE }}
    >
      {children}
    </Tag>
  )
}

/** Headline whose words rise out of a mask, one after another. Accented segments get the gradient. */
export function SplitWords({ segments, className, delay = 0.1, stagger = 0.055 }) {
  const reduce = useReducedMotion()
  let index = 0
  const nodes = []
  segments.forEach((seg, si) => {
    const words = seg.t.split(' ')
    words.forEach((word, wi) => {
      const i = index++
      nodes.push(
        <span key={`${si}-${wi}`} className="inline-block overflow-hidden pb-[0.12em] -mb-[0.12em] align-top">
          <motion.span
            className={cx('inline-block', seg.accent && 'text-gradient')}
            initial={reduce ? false : { y: '110%' }}
            animate={{ y: '0%' }}
            transition={{ duration: 0.9, delay: delay + i * stagger, ease: EASE }}
          >
            {word}
          </motion.span>
        </span>,
      )
      nodes.push(' ')
    })
  })
  nodes.pop()
  return <span className={className}>{nodes}</span>
}

/** Animates a number from 0 to `value` when it scrolls into view. Shows an em dash when there is no number. */
export function CountUp({ value, duration = 1.6 }) {
  const ref = useRef(null)
  const inView = useInView(ref, { once: true, margin: '-40px' })
  const reduce = useReducedMotion()
  const isNum = typeof value === 'number' && Number.isFinite(value)
  const [n, setN] = useState(0)

  useEffect(() => {
    if (!isNum) return
    if (reduce) { setN(value); return }
    if (!inView) return
    const controls = animate(0, value, { duration, ease: 'easeOut', onUpdate: (v) => setN(Math.round(v)) })
    return () => controls.stop()
  }, [inView, isNum, value, reduce, duration])

  return <span ref={ref}>{isNum ? n.toLocaleString() : '—'}</span>
}

/** Infinite horizontal ticker. Items are rendered twice so the loop is seamless. */
export function Marquee({ items, className }) {
  const set = items.map((t) => (
    <span key={t} className="flex shrink-0 items-center gap-10 pr-10">
      <span>{t}</span>
      <span className="h-1.5 w-1.5 shrink-0 rounded-full bg-brand-400" />
    </span>
  ))
  return (
    <div className={cx('marquee relative overflow-hidden', className)} aria-hidden="true">
      <div className="marquee-track flex w-max whitespace-nowrap">
        <div className="flex shrink-0 items-center">{set}</div>
        <div className="flex shrink-0 items-center">{set}</div>
      </div>
    </div>
  )
}

/** Soft light that follows the pointer across the card. */
export function Spotlight({ children, className, color = '96,165,250' }) {
  const [pos, setPos] = useState({ x: 0, y: 0 })
  const [hover, setHover] = useState(false)
  return (
    <div
      className={cx('relative overflow-hidden', className)}
      onPointerMove={(e) => {
        const r = e.currentTarget.getBoundingClientRect()
        setPos({ x: e.clientX - r.left, y: e.clientY - r.top })
      }}
      onPointerEnter={() => setHover(true)}
      onPointerLeave={() => setHover(false)}
    >
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 z-10 transition-opacity duration-500"
        style={{
          opacity: hover ? 1 : 0,
          background: `radial-gradient(360px circle at ${pos.x}px ${pos.y}px, rgba(${color},.22), transparent 70%)`,
        }}
      />
      {children}
    </div>
  )
}
