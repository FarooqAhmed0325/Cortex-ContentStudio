import { FileText, Hash, Megaphone, type LucideIcon } from 'lucide-react'
import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { CONTENT_TYPE_LABEL, TONE_LABEL, formatDate } from '../lib/utils'
import type { ContentType, DraftSummary } from '../types'
import { StatusBadge } from './ui'

export const TYPE_ICON: Record<ContentType, LucideIcon> = {
  blog: FileText,
  advertisement: Megaphone,
  caption: Hash,
}

/** One clickable row in a content list. */
export default function ContentRow({ draft, trailing }: { draft: DraftSummary; trailing?: ReactNode }) {
  const Icon = TYPE_ICON[draft.content_type]
  return (
    <li>
      <Link to={`/content/${draft.id}`} className="flex items-start gap-4 px-5 py-4 transition-colors hover:bg-slate-50">
        <span className="mt-0.5 flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-forest-50 text-forest-700">
          <Icon className="h-5 w-5" />
        </span>
        <span className="min-w-0 flex-1">
          <span className="flex flex-wrap items-center gap-2">
            <span className="truncate text-sm font-semibold text-slate-900">{draft.title}</span>
            <StatusBadge status={draft.status} />
          </span>
          <span className="mt-0.5 block truncate text-sm text-slate-500">{draft.excerpt || 'No content'}</span>
          <span className="mt-1.5 block text-xs text-slate-500">
            {CONTENT_TYPE_LABEL[draft.content_type]} · {TONE_LABEL[draft.tone]} · {draft.brand_name} · by {draft.creator_name} ·{' '}
            {formatDate(draft.created_at)}
          </span>
        </span>
        {trailing}
      </Link>
    </li>
  )
}
