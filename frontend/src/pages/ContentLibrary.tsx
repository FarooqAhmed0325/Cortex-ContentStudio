import { Library, PenLine, Search } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../app/AuthContext'
import ContentRow from '../components/ContentRow'
import {
  Button,
  Card,
  EmptyState,
  FilterSelect,
  InlineAlert,
  PageHeader,
  Pagination,
  Skeleton,
} from '../components/ui'
import { useDebounce, useFetch } from '../hooks/useFetch'
import { CONTENT_TYPES, STATUS_META, STATUS_OPTIONS } from '../lib/utils'
import { api } from '../services/api'

const PAGE_SIZE = 20

export default function ContentLibrary() {
  const { user } = useAuth()
  const isReviewer = user?.role === 'reviewer'
  const [search, setSearch] = useState('')
  const [contentType, setContentType] = useState('')
  const [status, setStatus] = useState('')
  const [page, setPage] = useState(1)
  const debouncedSearch = useDebounce(search, 300)

  // Any filter change returns to the first page.
  useEffect(() => {
    setPage(1)
  }, [debouncedSearch, contentType, status])

  const { data, loading, error, reload } = useFetch(
    () =>
      api.listContent({
        search: debouncedSearch.trim() || undefined,
        content_type: contentType || undefined,
        status: status || undefined,
        page,
        page_size: PAGE_SIZE,
      }),
    [debouncedSearch, contentType, status, page],
  )

  const filtering = Boolean(debouncedSearch.trim() || contentType || status)

  return (
    <div>
      <PageHeader
        title="Content Library"
        description={isReviewer ? 'Content that has been submitted for review.' : 'All the content you have generated.'}
        actions={
          !isReviewer && (
            <Link to="/studio">
              <Button icon={<PenLine className="h-4 w-4" />}>Create content</Button>
            </Link>
          )
        }
      />

      <Card>
        <div className="flex flex-col gap-3 border-b border-slate-100 p-4 sm:flex-row sm:items-center">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search titles and content"
              aria-label="Search content"
              maxLength={100}
              className="block w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm shadow-sm placeholder:text-slate-400 focus:border-forest-600 focus:outline-none focus:ring-2 focus:ring-forest-600/20"
            />
          </div>
          <FilterSelect value={contentType} onChange={(e) => setContentType(e.target.value)} aria-label="Filter by content type">
            <option value="">All types</option>
            {CONTENT_TYPES.map((t) => (
              <option key={t.value} value={t.value}>
                {t.label}
              </option>
            ))}
          </FilterSelect>
          <FilterSelect value={status} onChange={(e) => setStatus(e.target.value)} aria-label="Filter by status">
            <option value="">All statuses</option>
            {STATUS_OPTIONS.filter((s) => !(isReviewer && s === 'DRAFT')).map((s) => (
              <option key={s} value={s}>
                {STATUS_META[s].label}
              </option>
            ))}
          </FilterSelect>
        </div>

        {error && (
          <div className="p-4">
            <InlineAlert action={<Button size="sm" variant="secondary" onClick={reload}>Retry</Button>}>{error}</InlineAlert>
          </div>
        )}

        {loading && !data ? (
          <div className="space-y-4 p-5">
            {[0, 1, 2, 3].map((i) => (
              <Skeleton key={i} className="h-16 w-full" />
            ))}
          </div>
        ) : data && data.items.length === 0 ? (
          <EmptyState
            icon={<Library className="h-6 w-6" />}
            title={filtering ? 'No matching content' : 'No content yet'}
            description={
              filtering
                ? 'Try a different search or clear the filters.'
                : isReviewer
                  ? 'Submitted content will show up here.'
                  : 'Generate your first draft in Content Studio.'
            }
            action={
              filtering ? (
                <Button
                  variant="secondary"
                  onClick={() => {
                    setSearch('')
                    setContentType('')
                    setStatus('')
                  }}
                >
                  Clear filters
                </Button>
              ) : !isReviewer ? (
                <Link to="/studio">
                  <Button>Open Content Studio</Button>
                </Link>
              ) : undefined
            }
          />
        ) : (
          data && (
            <ul className={`divide-y divide-slate-100 ${loading ? 'opacity-60' : ''}`}>
              {data.items.map((draft) => (
                <ContentRow key={draft.id} draft={draft} />
              ))}
            </ul>
          )
        )}
      </Card>

      {data && <Pagination page={page} pageSize={PAGE_SIZE} total={data.total} onChange={setPage} />}
    </div>
  )
}
