import { Copy, MailPlus, RefreshCw, UserCheck, UserX, XCircle } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { useToast } from '../app/ToastContext'
import { Badge, Button, Card, CardHeader, ConfirmModal, EmptyState, InlineAlert, Modal, PageHeader, SelectField, Skeleton, TextField } from '../components/ui'
import { useFetch } from '../hooks/useFetch'
import { ROLE_LABEL, errorMessage, formatDate, formatDateTime } from '../lib/utils'
import { api } from '../services/api'
import type { InvitationCreated, Member, Role } from '../types'

const INVITE_STATUS_CLASS: Record<string, string> = {
  pending: 'bg-amber-50 text-amber-700 ring-amber-200',
  accepted: 'bg-emerald-50 text-emerald-700 ring-emerald-200',
  revoked: 'bg-slate-100 text-slate-600 ring-slate-200',
  expired: 'bg-rose-50 text-rose-700 ring-rose-200',
}

function Stat({ label, value }: { label: string; value: number }) {
  return (
    <Card className="p-4">
      <p className="text-xs text-slate-500">{label}</p>
      <p className="mt-1 text-2xl font-semibold text-slate-900">{value}</p>
    </Card>
  )
}

export default function ManageTeam() {
  const toast = useToast()
  const { data, loading, error, reload } = useFetch(() => api.getTeam(), [])
  const [inviteOpen, setInviteOpen] = useState(false)
  const [email, setEmail] = useState('')
  const [role, setRole] = useState<Role>('marketer')
  const [saving, setSaving] = useState(false)
  const [formError, setFormError] = useState<string | null>(null)
  const [created, setCreated] = useState<InvitationCreated | null>(null)
  const [toggling, setToggling] = useState<Member | null>(null)
  const [busy, setBusy] = useState(false)

  const copyLink = async (link: string) => {
    try {
      await navigator.clipboard.writeText(link)
      toast.success('Invitation link copied.')
    } catch {
      toast.error('Could not copy automatically. Select the link and copy it manually.')
    }
  }

  const sendInvite = async (event: FormEvent) => {
    event.preventDefault()
    setFormError(null)
    setSaving(true)
    try {
      const result = await api.invite({ email: email.trim(), role })
      setCreated(result)
      setEmail('')
      reload()
    } catch (err) {
      setFormError(errorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  const closeInvite = () => {
    setInviteOpen(false)
    setCreated(null)
    setFormError(null)
  }

  const resend = async (id: number) => {
    try {
      const result = await api.resendInvitation(id)
      setCreated(result)
      setInviteOpen(true)
      reload()
    } catch (err) {
      toast.error(errorMessage(err))
    }
  }

  const revoke = async (id: number) => {
    try {
      await api.revokeInvitation(id)
      toast.success('Invitation revoked.')
      reload()
    } catch (err) {
      toast.error(errorMessage(err))
    }
  }

  const confirmToggle = async () => {
    if (!toggling) return
    setBusy(true)
    try {
      if (toggling.is_active) await api.deactivateMember(toggling.id)
      else await api.reactivateMember(toggling.id)
      toast.success(toggling.is_active ? `${toggling.name} was deactivated.` : `${toggling.name} was reactivated.`)
      setToggling(null)
      reload()
    } catch (err) {
      toast.error(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div>
      <PageHeader
        title="Manage Team"
        description={data ? `People in ${data.organization.name}.` : 'Invite and manage your employees.'}
        actions={
          <Button icon={<MailPlus className="h-4 w-4" />} onClick={() => setInviteOpen(true)}>
            Invite team member
          </Button>
        }
      />

      {error && (
        <div className="mb-4">
          <InlineAlert action={<Button size="sm" variant="secondary" onClick={reload}>Retry</Button>}>{error}</InlineAlert>
        </div>
      )}

      {loading && !data ? (
        <Skeleton className="h-64 w-full" />
      ) : (
        data && (
          <div className="space-y-6">
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <Stat label="Active members" value={data.stats.members} />
              <Stat label="Marketers / Reviewers" value={data.stats.marketers + data.stats.reviewers} />
              <Stat label="Pending invitations" value={data.stats.pending_invitations} />
              <Stat label="Content items" value={data.stats.content_items} />
            </div>

            <Card>
              <CardHeader title="Members" description="Deactivated people cannot sign in, but their work is kept." />
              <ul className="divide-y divide-slate-100">
                {data.members.map((member) => (
                  <li key={member.id} className="flex flex-wrap items-center justify-between gap-3 px-5 py-3">
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-slate-900">{member.name}</p>
                      <p className="truncate text-xs text-slate-500">
                        {member.email} · joined {formatDate(member.created_at)}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <Badge className="bg-forest-50 text-forest-700 ring-forest-200">{ROLE_LABEL[member.role]}</Badge>
                      {!member.is_active && <Badge className="bg-rose-50 text-rose-700 ring-rose-200">Deactivated</Badge>}
                      {member.role !== 'owner' && (
                        <Button
                          size="sm"
                          variant="secondary"
                          icon={member.is_active ? <UserX className="h-4 w-4" /> : <UserCheck className="h-4 w-4" />}
                          onClick={() => setToggling(member)}
                        >
                          {member.is_active ? 'Deactivate' : 'Reactivate'}
                        </Button>
                      )}
                    </div>
                  </li>
                ))}
              </ul>
            </Card>

            <Card>
              <CardHeader title="Invitations" description="Each link works once and expires." />
              {data.invitations.length === 0 ? (
                <EmptyState icon={<MailPlus className="h-6 w-6" />} title="No invitations yet" description="Invite your first marketer or reviewer." />
              ) : (
                <ul className="divide-y divide-slate-100">
                  {data.invitations.map((inv) => (
                    <li key={inv.id} className="flex flex-wrap items-center justify-between gap-3 px-5 py-3">
                      <div className="min-w-0">
                        <p className="truncate text-sm font-medium text-slate-900">{inv.email}</p>
                        <p className="text-xs text-slate-500">
                          {ROLE_LABEL[inv.role]} · sent {formatDateTime(inv.created_at)} · expires {formatDateTime(inv.expires_at)}
                        </p>
                      </div>
                      <div className="flex items-center gap-2">
                        <Badge className={INVITE_STATUS_CLASS[inv.status]}>{inv.status}</Badge>
                        {inv.status === 'pending' && (
                          <>
                            <Button size="sm" variant="secondary" icon={<RefreshCw className="h-4 w-4" />} onClick={() => resend(inv.id)}>
                              Resend
                            </Button>
                            <Button size="sm" variant="ghost" icon={<XCircle className="h-4 w-4" />} onClick={() => revoke(inv.id)}>
                              Revoke
                            </Button>
                          </>
                        )}
                        {inv.status === 'expired' && (
                          <Button size="sm" variant="secondary" onClick={() => { setEmail(inv.email); setRole(inv.role); setInviteOpen(true) }}>
                            Invite again
                          </Button>
                        )}
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          </div>
        )
      )}

      <Modal
        open={inviteOpen}
        onClose={closeInvite}
        title={created ? 'Invitation created' : 'Invite a team member'}
        description={created ? undefined : 'They will receive a link to set a password and join your organization.'}
      >
        {created ? (
          <div className="space-y-3">
            {created.email_sent ? (
              <InlineAlert tone="info">An email with the link was sent to {created.invitation.email}.</InlineAlert>
            ) : (
              <InlineAlert tone="warning">
                No email was sent{created.email_error ? `: ${created.email_error}` : '.'} Share this link with {created.invitation.email} yourself.
              </InlineAlert>
            )}
            <div className="flex items-center gap-2">
              <input readOnly value={created.invite_link} className="w-full rounded-lg border border-slate-300 bg-slate-50 px-3 py-2 font-mono text-xs" onFocus={(e) => e.currentTarget.select()} />
              <Button variant="secondary" icon={<Copy className="h-4 w-4" />} onClick={() => copyLink(created.invite_link)}>
                Copy
              </Button>
            </div>
            <p className="text-xs text-slate-500">This link is only shown now. It works once and expires on {formatDateTime(created.invitation.expires_at)}.</p>
            <div className="flex justify-end">
              <Button onClick={closeInvite}>Done</Button>
            </div>
          </div>
        ) : (
          <form onSubmit={sendInvite} className="space-y-4">
            {formError && <InlineAlert>{formError}</InlineAlert>}
            <TextField label="Email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="colleague@company.com" />
            <SelectField label="Role" value={role} onChange={(e) => setRole(e.target.value as Role)}>
              <option value="marketer">Marketer</option>
              <option value="reviewer">Content Reviewer</option>
            </SelectField>
            <div className="flex justify-end gap-2">
              <Button variant="secondary" onClick={closeInvite}>
                Cancel
              </Button>
              <Button type="submit" loading={saving}>
                Send invitation
              </Button>
            </div>
          </form>
        )}
      </Modal>

      <ConfirmModal
        open={toggling !== null}
        title={toggling?.is_active ? 'Deactivate this person?' : 'Reactivate this person?'}
        message={
          toggling?.is_active
            ? `${toggling?.name} will be signed out and unable to sign in until you reactivate them. Their content is kept.`
            : `${toggling?.name} will be able to sign in again.`
        }
        confirmLabel={toggling?.is_active ? 'Deactivate' : 'Reactivate'}
        danger={Boolean(toggling?.is_active)}
        loading={busy}
        onConfirm={confirmToggle}
        onClose={() => setToggling(null)}
      />
    </div>
  )
}
