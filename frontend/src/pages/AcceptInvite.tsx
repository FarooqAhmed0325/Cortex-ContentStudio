import { useState, type FormEvent } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { useAuth } from '../app/AuthContext'
import AuthShell from '../components/AuthShell'
import { Button, InlineAlert, Skeleton, TextField } from '../components/ui'
import { useFetch } from '../hooks/useFetch'
import { ROLE_LABEL, errorMessage, formatDate } from '../lib/utils'
import { api } from '../services/api'

/** Public page opened from an invitation email. Role and organization come from the invitation, not from this form. */
export default function AcceptInvite() {
  const { token = '' } = useParams()
  const { startSession, user, logout } = useAuth()
  const navigate = useNavigate()
  const { data: invitation, loading, error } = useFetch(() => api.lookupInvitation(token), [token])
  const [name, setName] = useState('')
  const [password, setPassword] = useState('')
  const [formError, setFormError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const onSubmit = async (event: FormEvent) => {
    event.preventDefault()
    setFormError(null)
    setSubmitting(true)
    try {
      const result = await api.acceptInvitation({ token, name: name.trim(), password })
      startSession(result)
      navigate('/', { replace: true })
    } catch (err) {
      setFormError(errorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <AuthShell title="Join your team" subtitle="Set a password to finish creating your account.">
      {loading ? (
        <div className="space-y-3">
          <Skeleton className="h-16 w-full" />
          <Skeleton className="h-10 w-full" />
        </div>
      ) : error || !invitation ? (
        <div className="space-y-4">
          <InlineAlert>{error ?? 'This invitation link is not valid.'}</InlineAlert>
          <p className="text-sm text-slate-500">Ask your organization owner to send you a new invitation.</p>
          <Link to="/login" className="text-sm font-medium text-forest-700 hover:text-forest-800">
            Go to sign in
          </Link>
        </div>
      ) : (
        <form onSubmit={onSubmit} className="space-y-4">
          {user && (
            <InlineAlert tone="warning" action={<Button size="sm" variant="secondary" onClick={logout}>Sign out</Button>}>
              You are signed in as {user.email}. Accepting this invitation will switch to the new account.
            </InlineAlert>
          )}
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm">
            <p className="text-slate-500">You are invited to join</p>
            <p className="font-semibold text-slate-900">{invitation.organization_name}</p>
            <p className="mt-1 text-slate-600">
              as <span className="font-medium">{ROLE_LABEL[invitation.role]}</span> · expires {formatDate(invitation.expires_at)}
            </p>
          </div>
          {formError && <InlineAlert>{formError}</InlineAlert>}
          <TextField label="Email" type="email" value={invitation.email} readOnly disabled hint="Fixed by your invitation." />
          <TextField label="Your full name" autoComplete="name" required minLength={2} value={name} onChange={(e) => setName(e.target.value)} />
          <TextField
            label="Password"
            type="password"
            autoComplete="new-password"
            required
            minLength={8}
            maxLength={72}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            hint="At least 8 characters, with letters and numbers."
          />
          <Button type="submit" loading={submitting} className="w-full">
            Join {invitation.organization_name}
          </Button>
        </form>
      )}
    </AuthShell>
  )
}
