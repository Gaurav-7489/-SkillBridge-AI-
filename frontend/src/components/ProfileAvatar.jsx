import { useEffect, useState } from 'react'
import api from '../services/api'
import { initials } from '../utils/format'

const none = new Set() // user ids known to have no picture (avoids repeat 404s)

/** Profile pictures are private: fetch with the auth header and show via an object URL. */
export default function ProfileAvatar({ user, version = 0, size = 36 }) {
  const [src, setSrc] = useState(null)
  useEffect(() => {
    let url
    let alive = true
    if (version === 0 && none.has(user?.id)) return undefined
    api.get('/profile/picture', { responseType: 'blob' })
      .then((r) => { none.delete(user?.id); if (alive) { url = URL.createObjectURL(r.data); setSrc(url) } })
      .catch(() => { none.add(user?.id); if (alive) setSrc(null) })
    return () => { alive = false; if (url) URL.revokeObjectURL(url) }
  }, [version, user?.id])
  const style = { width: size, height: size }
  return src
    ? <img src={src} alt="" style={style} className="rounded-full object-cover" />
    : <span style={style} className="grid place-items-center rounded-full bg-brand-600 text-xs font-semibold text-white">{initials(user?.full_name)}</span>
}
