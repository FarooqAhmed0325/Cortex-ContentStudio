import { Building2 } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Badge, Button, Card, CardHeader, EmptyState, FilterSelect, InlineAlert, PageHeader, Pagination, Skeleton, TextField } from '../components/ui'
import { useDebounce, useFetch } from '../hooks/useFetch'
import { formatDate, formatDateTime } from '../lib/utils'
import { api } from '../services/api'

export const ORG_STATUS_CLASS: Record<string, string> = {
  active: 'bg-emerald-50 text-emerald-700 ring-emerald-200',
  suspended: 'bg-amber-50 text-amber-700 ring-amber-200',
  deactivated: 'bg-rose-50 text-rose-700 ring-rose-200',
}

const PAGE_SIZE = 20

function Stat({ label, value }: { label: string; value: number }) {
  return (
    <Card className="p-4">
      <p className="text-xs text-slate-500">{label}</p>
      <p className="mt-1 text-2xl font-semibold text-slate-900">{value}</p>
    </Card>
  )
}

export default function AdminOverview() {
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('')
  const [page, setPage] = useState(1)
  const debounced = useDebounce(search)
  const stats = useFetch(() => api.adminStats(), [])
  const orgs = useFetch(
    () => api.adminOrganizations({ search: debounced || undefined, status: status || undefined, page, page_size: PAGE_SIZE }),
    [debounced, status, page],
  )
  const logs = useFetch(() => api.adminAuditLogs(15), [])

  return (
    <div>
      <PageHeader title="Platform Admin" description="Organizations on the platform. Company content is never shown here." />

      {stats.data && (
        <div className="mb-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Stat label="Organizations" value={stats.data.organizations_total} />
          <Stat label="Active / suspended" value={stats.data.organizations_by_status.active ?? 0} />
          <Stat label="Employees (all roles)" value={stats.data.users_total} />
          <Stat label="Content items" value={stats.data.content_total} />
        </div>
      )}
      {stats.data && (
        <p className="-mt-3 mb-6 text-xs text-slate-500">
          {stats.data.organizations_by_status.suspended ?? 0} suspended · {stats.data.organizations_by_status.deactivated ?? 0} deactivated ·{' '}
          {stats.data.marketers} marketers · {stats.data.reviewers} reviewers · {stats.data.pending_invitations} pending invitations
        </p>
      )}
      {stats.error && <div className="mb-4"><InlineAlert>{stats.error}</InlineAlert></div>}

      <Card>
        <CardHeader title="Organizations" />
        <div className="flex flex-wrap gap-3 border-b border-slate-100 p-4">
          <div className="min-w-[14rem] flex-1">
            <TextField label="Search" value={search} onChange={(e) => { setSearch(e.target.value); setPage(1) }} placeholder="Organization, owner name or email" />
          </div>
          <div className="self-end">
            <FilterSelect value={status} onChange={(e) => { setStatus(e.target.value); setPage(1) }} aria-label="Filter by status">
              <option value="">All statuses</option>
              <option value="active">Active</option>
              <option value="suspended">Suspended</option>
              <option value="deactivated">Deactivated</option>
            </FilterSelect>
          </div>
        </div>

        {orgs.error && <div className="p-4"><InlineAlert action={<Button size="sm" variant="secondary" onClick={orgs.reload}>Retry</Button>}>{orgs.error}</InlineAlert></div>}
        {orgs.loading && !orgs.data ? (
          <div className="space-y-3 p-5">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-12 w-full" />)}</div>
        ) : orgs.data && orgs.data.items.length === 0 ? (
          <EmptyState icon={<Building2 className="h-6 w-6" />} title="No organizations found" description="Try a different search or filter." />
        ) : (
          orgs.data && (
            <>
              <ul className="divide-y divide-slate-100">
                {orgs.data.items.map((org) => (
                  <li key={org.id}>
                    <Link to={`/admin/organizations/${org.id}`} className="flex flex-wrap items-center justify-between gap-3 px-5 py-3 hover:bg-slate-50">
                      <div className="min-w-0">
                        <p className="truncate text-sm font-medium text-slate-900">{org.name}</p>
                        <p className="truncate text-xs text-slate-500">
                          Owner: {org.owner_name ?? '-'} ({org.owner_email ?? '-'}) · registered {formatDate(org.created_at)}
                        </p>
                      </div>
                      <div className="flex items-center gap-3">
                        <span className="text-xs text-slate-500">{org.member_count} people</span>
                        <Badge className={ORG_STATUS_CLASS[org.status]}>{org.status}</Badge>
                      </div>
                    </Link>
                  </li>
                ))}
              </ul>
              <Pagination page={orgs.data.page} pageSize={orgs.data.page_size} total={orgs.data.total} onChange={setPage} />
            </>
          )
        )}
      </Card>

      <Card className="mt-6">
        <CardHeader title="Recent audit log" description="Sensitive actions on the platform." />
        {logs.data && logs.data.length === 0 ? (
          <p className="p-5 text-sm text-slate-500">Nothing recorded yet.</p>
        ) : (
          <ul className="divide-y divide-slate-100">
            {logs.data?.map((entry) => (
              <li key={entry.id} className="flex flex-wrap items-center justify-between gap-2 px-5 py-2.5 text-sm">
                <span className="font-mono text-xs text-slate-700">{entry.action}</span>
                <span className="text-xs text-slate-500">
                  {entry.organization_id ? `org #${entry.organization_id} · ` : ''}
                  {formatDateTime(entry.created_at)}
                </span>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  )
}
