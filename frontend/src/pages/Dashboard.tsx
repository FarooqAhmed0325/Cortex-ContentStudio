import {
  CalendarClock,
  ClipboardCheck,
  FileText,
  Library,
  Megaphone,
  Palette,
  Hash,
  PenLine,
  type LucideIcon,
} from 'lucide-react'
import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../app/AuthContext'
import { Button, Card, CardHeader, EmptyState, InlineAlert, PageHeader, Skeleton, StatusBadge } from '../components/ui'
import { useFetch } from '../hooks/useFetch'
import { CONTENT_TYPE_LABEL, cn, formatDate, formatDateTime } from '../lib/utils'
import { api } from '../services/api'
import type { CalendarEvent, ContentType, DraftSummary } from '../types'

const TYPE_ICON: Record<ContentType, LucideIcon> = { blog: FileText, advertisement: Megaphone, caption: Hash }

function StatCard({
  label,
  value,
  to,
}: {
  label: string
  value: number
  to?: string
}) {
  const body = (
    <Card className={cn('px-5 py-5', to && 'transition-colors hover:border-slate-300')}>
      <p className="text-xs font-medium text-slate-500">{label}</p>
      <p className="mt-3 text-[28px] font-semibold leading-8 tabular-nums text-slate-950">{value}</p>
    </Card>
  )
  return to ? (
    <Link to={to} className="block rounded-xl">
      {body}
    </Link>
  ) : (
    body
  )
}

function DraftRow({ draft, trailing }: { draft: DraftSummary; trailing?: ReactNode }) {
  const Icon = TYPE_ICON[draft.content_type]
  return (
    <li>
      <Link to={`/content/${draft.id}`} className="flex items-center gap-3 px-5 py-3 transition-colors hover:bg-slate-50">
        <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-slate-100 text-slate-500">
          <Icon className="h-4 w-4" />
        </span>
        <span className="min-w-0 flex-1">
          <span className="block truncate text-sm font-medium text-slate-900">{draft.title}</span>
          <span className="block truncate text-xs text-slate-500">
            {CONTENT_TYPE_LABEL[draft.content_type]} · {draft.brand_name} · {draft.creator_name} · {formatDate(draft.created_at)}
          </span>
        </span>
        {trailing ?? <StatusBadge status={draft.status} />}
      </Link>
    </li>
  )
}

function ScheduleRow({ event }: { event: CalendarEvent }) {
  const Icon = TYPE_ICON[event.content_type]
  return (
    <li>
      <Link to={`/content/${event.draft_id}`} className="flex items-center gap-3 px-5 py-3 transition-colors hover:bg-slate-50">
        <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-forest-50 text-forest-700">
          <Icon className="h-4 w-4" />
        </span>
        <span className="min-w-0 flex-1">
          <span className="block truncate text-sm font-medium text-slate-900">{event.draft_title}</span>
          <span className="block truncate text-xs text-slate-500">{event.brand_name}</span>
        </span>
        <span className="shrink-0 text-xs font-medium text-slate-600">{formatDateTime(event.scheduled_at)}</span>
      </Link>
    </li>
  )
}

function ListSkeleton() {
  return (
    <div className="space-y-3 p-5">
      {[0, 1, 2].map((i) => (
        <Skeleton key={i} className="h-10 w-full" />
      ))}
    </div>
  )
}

export default function Dashboard() {
  const { user } = useAuth()
  const { data, loading, error, reload } = useFetch(() => api.dashboard(), [])
  const isReviewer = user?.role === 'reviewer'

  return (
    <div>
      <PageHeader
        title={isReviewer ? 'Review overview' : 'Content overview'}
        description={isReviewer ? 'Open submissions and review activity across your organization.' : 'Your content, review and scheduling activity.'}
        actions={
          !isReviewer && (
            <Link to="/studio">
              <Button icon={<PenLine className="h-4 w-4" />}>Create content</Button>
            </Link>
          )
        }
      />

      {error && (
        <div className="mb-6">
          <InlineAlert action={<Button size="sm" variant="secondary" onClick={reload}>Retry</Button>}>{error}</InlineAlert>
        </div>
      )}

      {loading && !data ? (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {[0, 1, 2, 3, 4, 5].map((i) => (
            <Skeleton key={i} className="h-28" />
          ))}
        </div>
      ) : (
        data && (
          <>
            {isReviewer ? (
              <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                <StatCard label="Pending reviews" value={data.stats.pending_reviews ?? 0} to="/reviews" />
                <StatCard label="Reviewed by me" value={data.stats.reviewed_by_me ?? 0} />
                <StatCard label="Approved by me" value={data.stats.approved_by_me ?? 0} />
                <StatCard label="Revisions requested" value={data.stats.revisions_requested_by_me ?? 0} />
              </div>
            ) : (
              <>
                {(data.stats.revision_requested ?? 0) > 0 && (
                  <div className="mb-4">
                    <InlineAlert
                      tone="warning"
                      action={
                        <Link to="/library" className="font-medium underline">
                          View
                        </Link>
                      }
                    >
                      {data.stats.revision_requested} {data.stats.revision_requested === 1 ? 'item needs' : 'items need'} changes
                      after review.
                    </InlineAlert>
                  </div>
                )}
                <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
                  <StatCard label="Total content" value={data.stats.total_content ?? 0} to="/library" />
                  <StatCard label="Drafts" value={data.stats.drafts ?? 0} to="/library" />
                  <StatCard label="Pending reviews" value={data.stats.in_review ?? 0} to="/library" />
                  <StatCard label="Approved" value={data.stats.approved ?? 0} to="/library" />
                  <StatCard label="Scheduled" value={data.stats.scheduled ?? 0} to="/calendar" />
                  <StatCard label="Brand profiles" value={data.stats.brands ?? 0} to="/brands" />
                </div>
              </>
            )}

            <div className="mt-6 grid gap-6 lg:grid-cols-3">
              <Card className="lg:col-span-2">
                {isReviewer ? (
                  <>
                    <CardHeader title="Waiting for review" description="Oldest submissions first" action={<Link to="/reviews" className="text-sm font-medium text-forest-700 hover:text-forest-800">Open queue</Link>} />
                    {data.pending_reviews.length === 0 ? (
                      <EmptyState icon={<ClipboardCheck className="h-6 w-6" />} title="You are all caught up" description="New submissions will appear here." />
                    ) : (
                      <ul className="divide-y divide-slate-100">
                        {data.pending_reviews.map((draft) => (
                          <DraftRow
                            key={draft.id}
                            draft={draft}
                            trailing={<span className="text-xs font-medium text-forest-700">Review</span>}
                          />
                        ))}
                      </ul>
                    )}
                  </>
                ) : (
                  <>
                    <CardHeader title="Recently created" action={<Link to="/library" className="text-sm font-medium text-forest-700 hover:text-forest-800">View all</Link>} />
                    {loading ? (
                      <ListSkeleton />
                    ) : data.recent_content.length === 0 ? (
                      <EmptyState
                        icon={<PenLine className="h-6 w-6" />}
                        title="No content yet"
                        description="Create a brand profile, then generate your first piece."
                        action={
                          <Link to="/studio">
                            <Button>Open Content Studio</Button>
                          </Link>
                        }
                      />
                    ) : (
                      <ul className="divide-y divide-slate-100">
                        {data.recent_content.map((draft) => (
                          <DraftRow key={draft.id} draft={draft} />
                        ))}
                      </ul>
                    )}
                  </>
                )}
              </Card>

              <div className="space-y-6">
                {!isReviewer && (
                  <Card>
                    <CardHeader title="Upcoming schedule" action={<Link to="/calendar" className="text-sm font-medium text-forest-700 hover:text-forest-800">Calendar</Link>} />
                    {data.upcoming_schedules.length === 0 ? (
                      <p className="px-5 py-8 text-center text-sm text-slate-500">Nothing scheduled yet. Approved content can be scheduled from the calendar.</p>
                    ) : (
                      <ul className="divide-y divide-slate-100">
                        {data.upcoming_schedules.map((event) => (
                          <ScheduleRow key={event.id} event={event} />
                        ))}
                      </ul>
                    )}
                  </Card>
                )}

                <Card>
                  <CardHeader title="Quick actions" />
                  <div className="grid gap-2 p-4">
                    {isReviewer ? (
                      <>
                        <QuickAction to="/reviews" icon={ClipboardCheck} label="Open review queue" />
                        <QuickAction to="/library" icon={Library} label="Browse submitted content" />
                      </>
                    ) : (
                      <>
                        <QuickAction to="/studio" icon={PenLine} label="Generate new content" />
                        <QuickAction to="/brands" icon={Palette} label="Manage brand voices" />
                        <QuickAction to="/library" icon={Library} label="Open content library" />
                        <QuickAction to="/calendar" icon={CalendarClock} label="Open content calendar" />
                      </>
                    )}
                  </div>
                </Card>
              </div>
            </div>
          </>
        )
      )}
    </div>
  )
}

function QuickAction({ to, icon: Icon, label }: { to: string; icon: LucideIcon; label: string }) {
  return (
    <Link
      to={to}
      className="flex items-center gap-3 rounded-lg border border-slate-200 px-3 py-2.5 text-sm font-medium text-slate-700 transition-colors hover:border-forest-200 hover:bg-forest-50 hover:text-forest-800"
    >
      <Icon className="h-4 w-4" />
      {label}
    </Link>
  )
}
