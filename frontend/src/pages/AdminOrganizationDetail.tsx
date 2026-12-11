import { ArrowLeft } from 'lucide-react'
import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useToast } from '../app/ToastContext'
import { Badge, Button, Card, CardHeader, InlineAlert, Modal, PageHeader, SelectField, Skeleton, TextField } from '../components/ui'
import { useFetch } from '../hooks/useFetch'
import { ROLE_LABEL, errorMessage, formatDate } from '../lib/utils'
import { api } from '../services/api'
import type { OrganizationStatus } from '../types'
import { ORG_STATUS_CLASS } from './AdminOverview'

export default function AdminOrganizationDetail() {
  const { id } = useParams()
  const orgId = Number(id)
  const toast = useToast()
  const { data, setData, loading, error, reload } = useFetch(() => api.adminOrganization(orgId), [orgId])
  const [open, setOpen] = useState(false)
  const [status, setStatus] = useState<OrganizationStatus>('active')
  const [reason, setReason] = useState('')
  const [saving, setSaving] = useState(false)

  const openDialog = () => {
    if (data) setStatus(data.organization.status)
    setReason('')
    setOpen(true)
  }

  const save = async () => {
    setSaving(true)
    try {
      setData(await api.adminSetOrganizationStatus(orgId, status, reason.trim()))
      toast.success('Organization status updated.')
      setOpen(false)
    } catch (err) {
      toast.error(errorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  return (
    <div>
      <Link to="/admin" className="mb-3 inline-flex items-center gap-1.5 text-sm text-slate-500 hover:text-slate-900">
        <ArrowLeft className="h-4 w-4" /> All organizations
      </Link>

      {error && <InlineAlert action={<Button size="sm" variant="secondary" onClick={reload}>Retry</Button>}>{error}</InlineAlert>}
      {loading && !data && <Skeleton className="h-64 w-full" />}

      {data && (
        <>
          <PageHeader
            title={data.organization.name}
            description={`${data.organization.industry || 'No industry given'} · registered ${formatDate(data.organization.created_at)}`}
            actions={
              <>
                <Badge className={ORG_STATUS_CLASS[data.organization.status]}>{data.organization.status}</Badge>
                <Button variant="secondary" onClick={openDialog}>
                  Change status
                </Button>
              </>
            }
          />

          <div className="mb-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {Object.entries(data.counts).map(([key, value]) => (
              <Card key={key} className="p-4">
                <p className="text-xs capitalize text-slate-500">{key.replace('_', ' ')}</p>
                <p className="mt-1 text-2xl font-semibold text-slate-900">{value}</p>
              </Card>
            ))}
          </div>
          <p className="-mt-3 mb-6 text-xs text-slate-500">Only counts are shown. Brands, content, reviews, calendars and exports stay private to the organization.</p>

          <Card>
            <CardHeader title="Owner and employees" />
            <ul className="divide-y divide-slate-100">
              {data.members.map((member) => (
                <li key={member.id} className="flex flex-wrap items-center justify-between gap-3 px-5 py-3">
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium text-slate-900">{member.name}</p>
                    <p className="truncate text-xs text-slate-500">
                      {member.email} · registered {formatDate(member.created_at)}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge className="bg-forest-50 text-forest-700 ring-forest-200">{ROLE_LABEL[member.role]}</Badge>
                    <Badge className={member.is_active ? ORG_STATUS_CLASS.active : ORG_STATUS_CLASS.deactivated}>
                      {member.is_active ? 'active' : 'deactivated'}
                    </Badge>
                  </div>
                </li>
              ))}
            </ul>
          </Card>

          <Modal
            open={open}
            onClose={() => setOpen(false)}
            title="Change organization status"
            description="Suspended or deactivated organizations cannot sign in or use the app. This is recorded in the audit log."
            footer={
              <>
                <Button variant="secondary" onClick={() => setOpen(false)}>
                  Cancel
                </Button>
                <Button onClick={save} loading={saving} disabled={status === data.organization.status}>
                  Save
                </Button>
              </>
            }
          >
            <div className="space-y-4">
              <SelectField label="Status" value={status} onChange={(e) => setStatus(e.target.value as OrganizationStatus)}>
                <option value="active">Active</option>
                <option value="suspended">Suspended</option>
                <option value="deactivated">Deactivated</option>
              </SelectField>
              <TextField label="Reason (optional)" maxLength={300} value={reason} onChange={(e) => setReason(e.target.value)} />
            </div>
          </Modal>
        </>
      )}
    </div>
  )
}
