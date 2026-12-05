import { useCallback, useEffect, useRef, useState } from 'react'
import api, { errorMessage } from '../services/api'

/** GET helper with loading / error / reload. `deps` re-fetch when they change. Pass url=null to skip. */
export default function useApi(url, params, deps = []) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(!!url)
  const [error, setError] = useState(null)
  const seq = useRef(0)

  const load = useCallback(async () => {
    if (!url) return
    const id = ++seq.current
    setLoading(true)
    setError(null)
    try {
      const res = await api.get(url, { params, paramsSerializer: { indexes: null } })
      if (id === seq.current) setData(res.data)
    } catch (e) {
      if (id === seq.current) setError(errorMessage(e))
    } finally {
      if (id === seq.current) setLoading(false)
    }
  }, [url, JSON.stringify(params)]) // eslint-disable-line

  useEffect(() => { load() }, [load, ...deps]) // eslint-disable-line
  return { data, loading, error, reload: load, setData }
}
