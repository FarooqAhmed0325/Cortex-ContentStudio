import { ClipboardCheck } from 'lucide-react'
import { useState } from 'react'
import ContentRow from '../components/ContentRow'
import { Button, Card, EmptyState, InlineAlert, PageHeader, Pagination, Skeleton } from '../components/ui'
import { useFetch } from '../hooks/useFetch'
import { formatDateTime } from '../lib/utils'
import { api } from '../services/api'

const PAGE_SIZE = 20

export default function ReviewQueue() {
  const [page, setPage] = useState(1)
  const { data, loading, error, reload } = useFetch(() => api.pendingReviews(page, PAGE_SIZE), [page])

  return (
    <div>
      <PageHeader
        title="Review Queue"
        description={data ? `${data.total} ${data.total === 1 ? 'submission is' : 'submissions are'} waiting. Oldest first.` : 'Content waiting for your decision.'}
        actions={
          <Button variant="secondary" onClick={reload} loading={loading && Boolean(data)}>
            Refresh
          </Button>
        }
      />

      {error && (
        <div className="mb-4">
          <InlineAlert action={<Button size="sm" variant="secondary" onClick={reload}>Retry</Button>}>{error}</InlineAlert>
        </div>
      )}

      <Card>
        {loading && !data ? (
          <div className="space-y-4 p-5">
            {[0, 1, 2].map((i) => (
              <Skeleton key={i} className="h-16 w-full" />
            ))}
          </div>
        ) : data && data.items.length === 0 ? (
          <EmptyState
            icon={<ClipboardCheck className="h-6 w-6" />}
            title="Nothing to review"
            description="When a marketer submits content for review it will show up here."
          />
        ) : (
          data && (
            <ul className="divide-y divide-slate-100">
              {data.items.map((draft) => (
                <ContentRow
                  key={draft.id}
                  draft={draft}
                  trailing={
                    <span className="hidden shrink-0 text-right sm:block">
                      <span className="block text-xs text-slate-500">Submitted</span>
                      <span className="block text-xs font-medium text-slate-700">{draft.submitted_at ? formatDateTime(draft.submitted_at) : '-'}</span>
                      <span className="mt-1 block text-xs font-medium text-forest-700">Review →</span>
                    </span>
                  }
                />
              ))}
            </ul>
          )
        )}
      </Card>

      {data && <Pagination page={page} pageSize={PAGE_SIZE} total={data.total} onChange={setPage} />}
    </div>
  )
}
