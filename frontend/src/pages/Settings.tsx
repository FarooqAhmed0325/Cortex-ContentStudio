import { CheckCircle2, Eye, EyeOff, LogOut, XCircle } from 'lucide-react'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../app/AuthContext'
import { Badge, Button, Card, CardHeader, PageHeader } from '../components/ui'
import { ROLE_LABEL, formatDate } from '../lib/utils'
import type { Role } from '../types'
import { API_BASE_URL, API_HEALTH_URL, api, ApiError } from '../services/api'

const PERMISSIONS: Record<Role, string[]> = {
  platform_admin: [
    'See every organization, its owner and its employees (metadata only)',
    'Activate, suspend or deactivate organizations',
    'View platform statistics and the audit log',
    'No access to any company\'s brands, content, reviews, calendar or exports',
  ],
  owner: [
    'Everything a marketer can do (brands, content, calendar, exports)',
    'Invite marketers and reviewers by email',
    'Deactivate or reactivate employees of your organization',
    'See your organization\'s team and statistics',
  ],
  marketer: [
    'Create and manage your organization\'s brand voice profiles',
    'Generate blogs, advertisements and captions',
    'Edit drafts and submit them for review',
    'Schedule approved content on the calendar',
    'Export approved content as TXT, PDF or DOCX',
  ],
  reviewer: [
    'View content submitted for review',
    'Approve content or request revisions with feedback',
    'See the review history of every submission',
  ],
}

export default function Settings() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [health, setHealth] = useState<'idle' | 'checking' | 'ok' | 'fail'>('idle')
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [showPasswords, setShowPasswords] = useState(false)
  const [passwordLoading, setPasswordLoading] = useState(false)
  const [passwordMessage, setPasswordMessage] = useState('')
  const [passwordError, setPasswordError] = useState('')

  if (!user) return null

  const checkConnection = async () => {
    setHealth('checking')
    try {
      const response = await fetch(API_HEALTH_URL)
      setHealth(response.ok ? 'ok' : 'fail')
    } catch {
      setHealth('fail')
    }
  }
  
    const handleChangePassword = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setPasswordMessage('')
    setPasswordError('')

    if (newPassword !== confirmPassword) {
      setPasswordError('New password and confirmation do not match.')
      return
    }

    if (newPassword.length < 8 || !/[a-zA-Z]/.test(newPassword) || !/[0-9]/.test(newPassword)) {
      setPasswordError('Password must contain at least 8 characters, including letters and numbers.')
      return
    }

    if (newPassword.trim() !== newPassword) {
      setPasswordError('Password cannot have leading or trailing spaces.')
      return
    }

    if (newPassword === currentPassword) {
      setPasswordError('Your new password must be different from your current password.')
      return
    }

    setPasswordLoading(true)

    try {
      const result = await api.changePassword({
        current_password: currentPassword,
        new_password: newPassword,
        confirm_password: confirmPassword,
      })

      setPasswordMessage(result.message)
      setCurrentPassword('')
      setNewPassword('')
      setConfirmPassword('')
    } catch (error) {
      setPasswordError(error instanceof ApiError ? error.message : 'Unable to change password. Please try again.')
    } finally {
      setPasswordLoading(false)
    }
  }

  return (
    <div>
      <PageHeader title="Settings" description="Your account and workspace information." />

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader title="Account" />
          <dl className="divide-y divide-slate-100 px-5 py-2 text-sm">
            <div className="flex justify-between gap-4 py-3">
              <dt className="text-slate-500">Name</dt>
              <dd className="font-medium text-slate-900">{user.name}</dd>
            </div>
            <div className="flex justify-between gap-4 py-3">
              <dt className="text-slate-500">Email</dt>
              <dd className="font-medium text-slate-900">{user.email}</dd>
            </div>
            {user.organization_name && (
              <div className="flex justify-between gap-4 py-3">
                <dt className="text-slate-500">Organization</dt>
                <dd className="font-medium text-slate-900">{user.organization_name}</dd>
              </div>
            )}
            <div className="flex justify-between gap-4 py-3">
              <dt className="text-slate-500">Role</dt>
              <dd>
                <Badge className="bg-forest-50 text-forest-800 ring-forest-200">{ROLE_LABEL[user.role]}</Badge>
              </dd>
            </div>
            <div className="flex justify-between gap-4 py-3">
              <dt className="text-slate-500">Member since</dt>
              <dd className="font-medium text-slate-900">{formatDate(user.created_at)}</dd>
            </div>
          </dl>
          <div className="border-t border-slate-100 p-5">
            <Button
              variant="secondary"
              icon={<LogOut className="h-4 w-4" />}
              onClick={() => {
                logout()
                navigate('/login')
              }}
            >
              Sign out
            </Button>
          </div>
        </Card>

        <Card>
          <CardHeader title="What your role can do" description="Permissions are enforced by the server." />
          <ul className="space-y-2.5 p-5 text-sm text-slate-700">
            {PERMISSIONS[user.role].map((item) => (
              <li key={item} className="flex items-start gap-2.5">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-500" />
                {item}
              </li>
            ))}
          </ul>
        </Card>

        <Card className="lg:col-span-2">
          <CardHeader
            title="Security"
            description="Update your account password."
          />

          <form onSubmit={handleChangePassword} className="space-y-4 p-5">
            <div>
              <label className="mb-1.5 block text-sm font-medium text-slate-700">
                Current password
              </label>
              <div className="relative">
                <input
                  type={showPasswords ? 'text' : 'password'}
                  value={currentPassword}
                  onChange={(e) => setCurrentPassword(e.target.value)}
                  required
                  autoComplete="current-password"
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 pr-11 text-sm outline-none transition-colors focus:border-forest-700 focus:ring-2 focus:ring-forest-700/15"
                  placeholder="Enter current password"
                />
                <button
                  type="button"
                  onClick={() => setShowPasswords((value) => !value)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-500"
                  aria-label={showPasswords ? 'Hide passwords' : 'Show passwords'}
                >
                  {showPasswords ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </div>
            </div>

            <div>
              <label className="mb-1.5 block text-sm font-medium text-slate-700">
                New password
              </label>
              <input
                type={showPasswords ? 'text' : 'password'}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                required
                minLength={8}
                autoComplete="new-password"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none transition-colors focus:border-forest-700 focus:ring-2 focus:ring-forest-700/15"
                placeholder="Enter new password"
              />
              <p className="mt-1 text-xs text-slate-500">
                At least 8 characters, including letters and numbers.
              </p>
            </div>

            <div>
              <label className="mb-1.5 block text-sm font-medium text-slate-700">
                Confirm new password
              </label>
              <input
                type={showPasswords ? 'text' : 'password'}
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                required
                autoComplete="new-password"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none transition-colors focus:border-forest-700 focus:ring-2 focus:ring-forest-700/15"
                placeholder="Confirm new password"
              />
            </div>

            {passwordError && (
              <p role="alert" className="rounded-lg bg-rose-50 p-3 text-sm text-rose-700">
                {passwordError}
              </p>
            )}

            {passwordMessage && (
              <p role="status" className="rounded-lg bg-emerald-50 p-3 text-sm text-emerald-700">
                {passwordMessage}
              </p>
            )}

            <Button type="submit" loading={passwordLoading} disabled={passwordLoading}>
              Change password
            </Button>
          </form>
        </Card>

        <Card className="lg:col-span-2">
          <CardHeader title="Connection" description="Where this app sends its requests." />
          <div className="flex flex-col gap-4 p-5 sm:flex-row sm:items-center sm:justify-between">
            <div className="text-sm">
              <p className="text-slate-500">API address</p>
              <p className="mt-0.5 font-mono text-slate-900">{API_BASE_URL}</p>
            </div>
            <div className="flex items-center gap-3">
              {health === 'ok' && (
                <span className="flex items-center gap-1.5 text-sm text-emerald-600">
                  <CheckCircle2 className="h-4 w-4" /> Connected
                </span>
              )}
              {health === 'fail' && (
                <span className="flex items-center gap-1.5 text-sm text-rose-600">
                  <XCircle className="h-4 w-4" /> Cannot reach the API
                </span>
              )}
              <Button variant="secondary" onClick={() => void checkConnection()} loading={health === 'checking'}>
                Test connection
              </Button>
            </div>
          </div>
        </Card>
      </div>
    </div>
  )
}

 

