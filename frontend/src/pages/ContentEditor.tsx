import { ArrowLeft, CalendarPlus, Check, CheckCircle2, Download, MessageSquareWarning, RotateCcw } from 'lucide-react'
import { useState, type ReactNode } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useAuth } from '../app/AuthContext'
import { useToast } from '../app/ToastContext'
import DraftEditor from '../components/DraftEditor'
import ScheduleModal from '../components/ScheduleModal'
import {
  Badge,
  Button,
  Card,
  CardHeader,
  InlineAlert,
  Skeleton,
  StatusBadge,
  TextAreaField,
} from '../components/ui'
import { useFetch } from '../hooks/useFetch'
import { CONTENT_TYPE_LABEL, TONE_LABEL, errorMessage, formatDateTime } from '../lib/utils'
import { api, downloadExport } from '../services/api'
import type { Draft, ExportFormat } from '../types'

const EXPORT_FORMATS: Array<{ value: ExportFormat; label: string }> = [
  { value: 'pdf', label: 'PDF' },
  { value: 'docx', label: 'Word (DOCX)' },
  { value: 'txt', label: 'Text (TXT)' },
]

function Detail({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex items-start justify-between gap-4 py-2 text-sm">
      <dt className="text-slate-500">{label}</dt>
      <dd className="text-right font-medium text-slate-900">{children}</dd>
    </div>
  )
}

export default function ContentEditor() {
  const { id } = useParams()
  const draftId = Number(id)
  const { user } = useAuth()
  const toast = useToast()
  const isMarketer = user?.role === 'marketer' || user?.role === 'owner' // owners have all marketer abilities
  const isReviewer = user?.role === 'reviewer'

  const { data: draft, setData: setDraft, loading, error, reload } = useFetch(() => api.getContent(draftId), [draftId])
  const { data: reviews, reload: reloadReviews } = useFetch(() => api.reviewHistory(draftId), [draftId])

  const [feedback, setFeedback] = useState('')
  const [deciding, setDeciding] = useState<'APPROVED' | 'REVISION_REQUESTED' | null>(null)
  const [exporting, setExporting] = useState<ExportFormat | null>(null)
  const [scheduleOpen, setScheduleOpen] = useState(false)

  if (!Number.isInteger(draftId) || draftId <= 0) {
    return <InlineAlert>This content link is not valid.</InlineAlert>
  }

  if (loading && !draft) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-8 w-64" />
        <div className="grid gap-6 lg:grid-cols-3">
          <Skeleton className="h-[34rem] lg:col-span-2" />
          <Skeleton className="h-72" />
        </div>
      </div>
    )
  }

  if (error || !draft) {
    return (
      <div className="space-y-4">
        <Link to="/library" className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900">
          <ArrowLeft className="h-4 w-4" /> Back to library
        </Link>
        <InlineAlert action={<Button size="sm" variant="secondary" onClick={reload}>Retry</Button>}>
          {error ?? 'This content could not be loaded.'}
        </InlineAlert>
      </div>
    )
  }

  const onDraftChanged = (updated: Draft) => {
    setDraft(updated)
    if (updated.status !== draft.status) reloadReviews()
  }

  const decide = async (decision: 'APPROVED' | 'REVISION_REQUESTED') => {
    if (decision === 'REVISION_REQUESTED' && !feedback.trim()) {
      toast.error('Add feedback so the marketer knows what to change.')
      return
    }
    setDeciding(decision)
    try {
      const result = await api.review(draft.id, decision, feedback.trim())
      setDraft(result.draft)
      setFeedback('')
      reloadReviews()
      toast.success(decision === 'APPROVED' ? 'Content approved.' : 'Revision requested.')
    } catch (err) {
      toast.error(errorMessage(err))
    } finally {
      setDeciding(null)
    }
  }

  const exportAs = async (format: ExportFormat) => {
    setExporting(format)
    try {
      const record = await api.createExport(draft.id, format)
      await downloadExport(record)
      toast.success(`${format.toUpperCase()} exported.`)
    } catch (err) {
      toast.error(errorMessage(err))
    } finally {
      setExporting(null)
    }
  }

  const latestReview = reviews && reviews.length > 0 ? reviews[reviews.length - 1] : null
  const tomorrowTenAm = new Date()
  tomorrowTenAm.setDate(tomorrowTenAm.getDate() + 1)
  tomorrowTenAm.setHours(10, 0, 0, 0)

  const options = Object.entries(draft.generation_options).filter(([, value]) => value !== null && value !== '')

  return (
    <div>
      <Link to={isReviewer ? '/reviews' : '/library'} className="mb-4 inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900">
        <ArrowLeft className="h-4 w-4" /> {isReviewer ? 'Back to review queue' : 'Back to library'}
      </Link>

      <div className="mb-6 flex flex-wrap items-center gap-3">
        <h1 className="text-2xl font-semibold tracking-tight text-slate-900">{draft.title}</h1>
        <StatusBadge status={draft.status} />
      </div>

      {isMarketer && draft.status === 'REVISION_REQUESTED' && latestReview && (
        <div className="mb-6">
          <InlineAlert tone="warning">
            <p className="font-medium">{latestReview.reviewer_name} requested changes:</p>
            <p className="mt-1 whitespace-pre-wrap">{latestReview.feedback}</p>
          </InlineAlert>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <DraftEditor draft={draft} canEdit={isMarketer} onChange={onDraftChanged} />
        </div>

        <div className="space-y-6">
          {isReviewer && (
            <Card>
              <CardHeader title="Review" description={draft.status === 'IN_REVIEW' ? 'Approve this content or ask for changes.' : undefined} />
              <div className="space-y-4 p-5">
                {draft.status === 'IN_REVIEW' ? (
                  <>
                    <TextAreaField
                      label="Feedback"
                      rows={4}
                      maxLength={4000}
                      value={feedback}
                      onChange={(e) => setFeedback(e.target.value)}
                      placeholder="What works, and what should change?"
                      hint="Required when requesting a revision."
                    />
                    <div className="flex flex-col gap-2 sm:flex-row lg:flex-col xl:flex-row">
                      <Button
                        className="flex-1"
                        icon={<Check className="h-4 w-4" />}
                        loading={deciding === 'APPROVED'}
                        disabled={deciding !== null}
                        onClick={() => void decide('APPROVED')}
                      >
                        Approve
                      </Button>
                      <Button
                        variant="secondary"
                        className="flex-1"
                        icon={<RotateCcw className="h-4 w-4" />}
                        loading={deciding === 'REVISION_REQUESTED'}
                        disabled={deciding !== null}
                        onClick={() => void decide('REVISION_REQUESTED')}
                      >
                        Request revision
                      </Button>
                    </div>
                  </>
                ) : (
                  <p className="text-sm text-slate-500">This content is not waiting for review (status: {draft.status.toLowerCase().replace('_', ' ')}).</p>
                )}
              </div>
            </Card>
          )}

          {isMarketer && (draft.status === 'APPROVED' || draft.status === 'SCHEDULED') && (
            <Card>
              <CardHeader title="Approved content" description="Schedule it or download a copy." />
              <div className="space-y-4 p-5">
                {draft.status === 'APPROVED' ? (
                  <Button className="w-full" icon={<CalendarPlus className="h-4 w-4" />} onClick={() => setScheduleOpen(true)}>
                    Schedule on calendar
                  </Button>
                ) : (
                  <div className="flex items-center justify-between rounded-lg bg-forest-50 px-3 py-2.5 text-sm text-forest-800">
                    <span className="flex items-center gap-2">
                      <CheckCircle2 className="h-4 w-4" /> Scheduled
                    </span>
                    <Link to="/calendar" className="font-medium underline">
                      Open calendar
                    </Link>
                  </div>
                )}
                <div>
                  <p className="mb-2 text-sm font-medium text-slate-700">Export</p>
                  <div className="grid grid-cols-3 gap-2">
                    {EXPORT_FORMATS.map(({ value, label }) => (
                      <Button
                        key={value}
                        variant="secondary"
                        size="sm"
                        icon={<Download className="h-3.5 w-3.5" />}
                        loading={exporting === value}
                        disabled={exporting !== null}
                        onClick={() => void exportAs(value)}
                        title={label}
                      >
                        {value.toUpperCase()}
                      </Button>
                    ))}
                  </div>
                </div>
              </div>
            </Card>
          )}

          <Card>
            <CardHeader title="Details" />
            <dl className="divide-y divide-slate-100 px-5 py-2">
              <Detail label="Type">{CONTENT_TYPE_LABEL[draft.content_type]}</Detail>
              <Detail label="Tone">{TONE_LABEL[draft.tone]}</Detail>
              <Detail label="Brand">{draft.brand_name}</Detail>
              <Detail label="Created by">{draft.creator_name}</Detail>
              <Detail label="Created">{formatDateTime(draft.created_at)}</Detail>
              <Detail label="Last updated">{formatDateTime(draft.updated_at)}</Detail>
              {draft.submitted_at && <Detail label="Submitted">{formatDateTime(draft.submitted_at)}</Detail>}
            </dl>
            {options.length > 0 && (
              <div className="border-t border-slate-100 px-5 py-3">
                <p className="mb-2 text-xs font-medium text-slate-500">Generation options</p>
                <div className="flex flex-wrap gap-1.5">
                  {options.map(([key, value]) => (
                    <Badge key={key}>
                      {key.replace(/_/g, ' ')}: {String(value)}
                    </Badge>
                  ))}
                </div>
              </div>
            )}
          </Card>

          <Card>
            <CardHeader title="Review history" />
            {!reviews || reviews.length === 0 ? (
              <p className="px-5 py-6 text-sm text-slate-500">No review decisions yet.</p>
            ) : (
              <ol className="space-y-4 p-5">
                {[...reviews].reverse().map((review) => (
                  <li key={review.id} className="flex gap-3">
                    <span
                      className={`mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full ${
                        review.decision === 'APPROVED' ? 'bg-emerald-50 text-emerald-600' : 'bg-rose-50 text-rose-600'
                      }`}
                    >
                      {review.decision === 'APPROVED' ? <Check className="h-4 w-4" /> : <MessageSquareWarning className="h-4 w-4" />}
                    </span>
                    <div className="min-w-0 text-sm">
                      <p className="font-medium text-slate-900">
                        {review.decision === 'APPROVED' ? 'Approved' : 'Revision requested'} by {review.reviewer_name}
                      </p>
                      <p className="text-xs text-slate-500">{formatDateTime(review.reviewed_at)}</p>
                      {review.feedback && <p className="mt-1.5 whitespace-pre-wrap text-slate-700">{review.feedback}</p>}
                    </div>
                  </li>
                ))}
              </ol>
            )}
          </Card>
        </div>
      </div>

      <ScheduleModal
        open={scheduleOpen}
        title="Schedule content"
        description={draft.title}
        submitLabel="Schedule"
        initialDate={tomorrowTenAm}
        onClose={() => setScheduleOpen(false)}
        onSubmit={async (iso) => {
          await api.schedule(draft.id, iso)
          toast.success('Scheduled on the calendar.')
          setScheduleOpen(false)
          reload()
        }}
      />
    </div>
  )
}
