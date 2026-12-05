import { useEffect, useRef, useState } from 'react'
import { Camera, Trash2 } from 'lucide-react'
import api, { errorMessage } from '../services/api'
import useApi from '../hooks/useApi'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import ProfileAvatar from '../components/ProfileAvatar'
import { Button, Card, CardHeader, CardSkeleton, Input, PageHeader, Select, Textarea } from '../components/ui'

export default function Profile() {
  const { user, setUser } = useAuth()
  const toast = useToast()
  const { data, loading, reload } = useApi('/profile')
  const { data: roles } = useApi('/jobs/roles')
  const [f, setF] = useState(null)
  const [errs, setErrs] = useState({})
  const [busy, setBusy] = useState(false)
  const file = useRef(null)

  useEffect(() => { if (data) setF({ ...data, interests: (data.interests || []).join(', ') }) }, [data])
  if (loading || !f) return <CardSkeleton rows={6} />
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })

  const save = async (e) => {
    e.preventDefault()
    const er = {}
    if (!f.full_name || f.full_name.trim().length < 2) er.full_name = 'Name is required'
    if (f.graduation_year && (f.graduation_year < 1990 || f.graduation_year > 2100)) er.graduation_year = 'Enter a valid year'
    if (f.hours_per_week && (f.hours_per_week < 1 || f.hours_per_week > 60)) er.hours_per_week = 'Between 1 and 60'
    setErrs(er)
    if (Object.keys(er).length) return
    setBusy(true)
    try {
      const body = { ...f, interests: f.interests.split(',').map((s) => s.trim()).filter(Boolean), graduation_year: f.graduation_year ? Number(f.graduation_year) : null, hours_per_week: Number(f.hours_per_week) || 8 }
      for (const k of ['id', 'email', 'role', 'has_picture']) delete body[k]
      for (const k of Object.keys(body)) if (body[k] === '') body[k] = null
      const { data: out } = await api.put('/profile', body)
      setUser({ ...user, full_name: out.full_name })
      toast.success('Profile saved'); reload()
    } catch (err) { toast.error(errorMessage(err)) } finally { setBusy(false) }
  }
  const upload = async (e) => {
    const fl = e.target.files?.[0]; if (!fl) return
    const fd = new FormData(); fd.append('file', fl)
    try { await api.post('/profile/picture', fd); setUser({ ...user, pic: Date.now() }); toast.success('Profile picture updated') }
    catch (err) { toast.error(errorMessage(err)) }
    e.target.value = ''
  }
  const removePic = async () => { await api.delete('/profile/picture'); setUser({ ...user, pic: Date.now() }); toast.info('Picture removed') }

  return (
    <div>
      <PageHeader title="Profile" subtitle="Your details personalise roadmaps, job recommendations and interview questions." />
      <form onSubmit={save} className="grid gap-6 lg:grid-cols-3" noValidate>
        <Card className="flex flex-col items-center text-center lg:col-span-1">
          <ProfileAvatar user={user} version={user?.pic} size={96} />
          <p className="mt-3 font-semibold text-navy-900">{user?.full_name}</p><p className="text-sm text-slate-500">{user?.email}</p>
          <input ref={file} type="file" accept="image/png,image/jpeg,image/webp" className="hidden" onChange={upload} aria-label="Upload profile picture" />
          <div className="mt-4 flex gap-2"><Button type="button" variant="secondary" size="sm" icon={Camera} onClick={() => file.current.click()}>Change photo</Button>{data.has_picture && <Button type="button" variant="ghost" size="sm" icon={Trash2} onClick={removePic}>Remove</Button>}</div>
          <p className="mt-2 text-xs text-slate-400">PNG, JPEG or WEBP, up to 2 MB. Private to you.</p>
        </Card>
        <div className="space-y-6 lg:col-span-2">
          <Card>
            <CardHeader title="Personal" />
            <div className="grid gap-4 sm:grid-cols-2">
              <Input id="full_name" label="Full name" value={f.full_name || ''} onChange={set('full_name')} error={errs.full_name} />
              <Input id="phone" label="Phone" value={f.phone || ''} onChange={set('phone')} />
              <Input id="location" label="Location" value={f.location || ''} onChange={set('location')} />
              <Input id="linkedin" label="LinkedIn URL" value={f.linkedin_url || ''} onChange={set('linkedin_url')} />
              <Input id="github" label="GitHub URL" value={f.github_url || ''} onChange={set('github_url')} />
            </div>
            <div className="mt-4"><Textarea id="bio" label="Short bio" value={f.bio || ''} onChange={set('bio')} maxLength={1500} /></div>
          </Card>
          <Card>
            <CardHeader title="Education" />
            <div className="grid gap-4 sm:grid-cols-2">
              <Input id="uni" label="University / college" value={f.university || ''} onChange={set('university')} />
              <Input id="degree" label="Degree" value={f.degree || ''} onChange={set('degree')} placeholder="e.g. BCA" />
              <Input id="field" label="Field of study" value={f.field_of_study || ''} onChange={set('field_of_study')} placeholder="e.g. AI / ML" />
              <Input id="grad" label="Graduation year" type="number" value={f.graduation_year || ''} onChange={set('graduation_year')} error={errs.graduation_year} />
            </div>
          </Card>
          <Card>
            <CardHeader title="Career goals" />
            <div className="grid gap-4 sm:grid-cols-2">
              <Select id="role" label="Target career role" value={f.target_role || ''} onChange={set('target_role')}>
                <option value="">Not set</option>{(roles || []).map((r) => <option key={r}>{r}</option>)}
              </Select>
              <Select id="exp" label="Experience level" value={f.experience_level} onChange={set('experience_level')}>
                <option value="fresher">Fresher / student</option><option value="junior">Junior (0-2 yrs)</option><option value="mid">Mid (2+ yrs)</option>
              </Select>
              <Input id="hpw" label="Study hours per week" type="number" min="1" max="60" value={f.hours_per_week || ''} onChange={set('hours_per_week')} error={errs.hours_per_week} hint="(used for roadmaps)" />
              <Input id="interests" label="Interests" value={f.interests} onChange={set('interests')} hint="(comma separated)" placeholder="NLP, web development" />
            </div>
          </Card>
          <div className="flex justify-end"><Button type="submit" loading={busy} size="lg">Save changes</Button></div>
        </div>
      </form>
    </div>
  )
}
