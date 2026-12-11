import { CalendarPlus, ChevronLeft, ChevronRight, ExternalLink, Pencil, X } from 'lucide-react'
import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { useToast } from '../app/ToastContext'
import ScheduleModal from '../components/ScheduleModal'
import { TYPE_ICON } from '../components/ContentRow'
import { Button, Card, CardHeader, ConfirmModal, InlineAlert, PageHeader, SelectField } from '../components/ui'
import { useFetch } from '../hooks/useFetch'
import { CONTENT_TYPE_LABEL, cn, dayKey, errorMessage, formatTime } from '../lib/utils'
import { api } from '../services/api'
import type { CalendarEvent } from '../types'

const WEEKDAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
const MAX_CHIPS = 2

/** 6 weeks x 7 days starting on the Sunday on or before the 1st of the month. */
function buildGrid(month: Date): Date[] {
  const first = new Date(month.getFullYear(), month.getMonth(), 1)
  const start = new Date(first.getFullYear(), first.getMonth(), 1 - first.getDay())
  return Array.from({ length: 42 }, (_, i) => new Date(start.getFullYear(), start.getMonth(), start.getDate() + i))
}

function defaultScheduleDate(day: Date): Date {
  const candidate = new Date(day.getFullYear(), day.getMonth(), day.getDate(), 10, 0, 0, 0)
  if (candidate.getTime() > Date.now()) return candidate
  const tomorrow = new Date()
  tomorrow.setDate(tomorrow.getDate() + 1)
  tomorrow.setHours(10, 0, 0, 0)
  return tomorrow
}

export default function ContentCalendar() {
  const toast = useToast()
  const today = new Date()
  const [month, setMonth] = useState(new Date(today.getFullYear(), today.getMonth(), 1))
  const [selected, setSelected] = useState<Date>(new Date(today.getFullYear(), today.getMonth(), today.getDate()))

  const grid = useMemo(() => buildGrid(month), [month])
  const rangeStart = grid[0]
  const rangeEnd = new Date(grid[41].getFullYear(), grid[41].getMonth(), grid[41].getDate() + 1)

  const { data: events, loading, error, reload } = useFetch(
    () => api.listCalendar(rangeStart.toISOString(), rangeEnd.toISOString()),
    [rangeStart.getTime()],
  )
  const { data: approved, reload: reloadApproved } = useFetch(
    () => api.listContent({ status: 'APPROVED', page_size: 100 }),
    [],
  )

  const [scheduleOpen, setScheduleOpen] = useState(false)
  const [pickedDraftId, setPickedDraftId] = useState<number | ''>('')
  const [rescheduling, setRescheduling] = useState<CalendarEvent | null>(null)
  const [cancelling, setCancelling] = useState<CalendarEvent | null>(null)
  const [cancelBusy, setCancelBusy] = useState(false)

  const byDay = useMemo(() => {
    const map = new Map<string, CalendarEvent[]>()
    for (const event of events ?? []) {
      const key = dayKey(new Date(event.scheduled_at))
      map.set(key, [...(map.get(key) ?? []), event])
    }
    return map
  }, [events])

  const selectedEvents = byDay.get(dayKey(selected)) ?? []
  const todayKey = dayKey(today)
  const approvedItems = approved?.items ?? []

  const goToMonth = (offset: number) => setMonth((current) => new Date(current.getFullYear(), current.getMonth() + offset, 1))
  const goToToday = () => {
    setMonth(new Date(today.getFullYear(), today.getMonth(), 1))
    setSelected(new Date(today.getFullYear(), today.getMonth(), today.getDate()))
  }

  const openScheduleDialog = () => {
    setPickedDraftId(approvedItems[0]?.id ?? '')
    setScheduleOpen(true)
  }

  const confirmCancel = async () => {
    if (!cancelling) return
    setCancelBusy(true)
    try {
      await api.cancelSchedule(cancelling.id)
      toast.success('Schedule cancelled. The content is approved again.')
      setCancelling(null)
      reload()
      reloadApproved()
    } catch (err) {
      toast.error(errorMessage(err))
      setCancelling(null)
    } finally {
      setCancelBusy(false)
    }
  }

  return (
    <div>
      <PageHeader
        title="Content Calendar"
        description="Plan when approved content goes out. Scheduling is internal: nothing is posted to social networks."
        actions={
          <Button icon={<CalendarPlus className="h-4 w-4" />} onClick={openScheduleDialog}>
            Schedule content
          </Button>
        }
      />

      {error && (
        <div className="mb-4">
          <InlineAlert action={<Button size="sm" variant="secondary" onClick={reload}>Retry</Button>}>{error}</InlineAlert>
        </div>
      )}

      <div className="grid gap-6 xl:grid-cols-3">
        <Card className="xl:col-span-2">
          <div className="flex items-center justify-between border-b border-slate-100 px-5 py-3">
            <h2 className="text-base font-semibold text-slate-900">
              {month.toLocaleDateString(undefined, { month: 'long', year: 'numeric' })}
            </h2>
            <div className="flex items-center gap-1">
              <Button variant="secondary" size="sm" onClick={goToToday}>
                Today
              </Button>
              <button type="button" onClick={() => goToMonth(-1)} className="rounded-md p-1.5 text-slate-600 hover:bg-slate-100" aria-label="Previous month">
                <ChevronLeft className="h-5 w-5" />
              </button>
              <button type="button" onClick={() => goToMonth(1)} className="rounded-md p-1.5 text-slate-600 hover:bg-slate-100" aria-label="Next month">
                <ChevronRight className="h-5 w-5" />
              </button>
            </div>
          </div>

          <div className="grid grid-cols-7 border-b border-slate-100 bg-slate-50 text-center text-xs font-medium text-slate-600">
            {WEEKDAYS.map((day) => (
              <div key={day} className="py-2">
                {day}
              </div>
            ))}
          </div>

          <div className={cn('grid grid-cols-7', loading && 'opacity-60')}>
            {grid.map((date) => {
              const key = dayKey(date)
              const dayEvents = byDay.get(key) ?? []
              const inMonth = date.getMonth() === month.getMonth()
              const isSelected = key === dayKey(selected)
              const isToday = key === todayKey
              return (
                <button
                  key={key}
                  type="button"
                  onClick={() => setSelected(date)}
                  aria-label={`${date.toDateString()}${dayEvents.length ? `, ${dayEvents.length} scheduled` : ''}`}
                  aria-pressed={isSelected}
                  className={cn(
                    'flex min-h-[5.5rem] flex-col items-stretch gap-1 border-b border-r border-slate-100 p-1.5 text-left transition-colors hover:bg-slate-50',
                    !inMonth && 'bg-slate-50/60',
                    isSelected && 'bg-forest-100/70 ring-1 ring-inset ring-forest-500',
                  )}
                >
                  <span
                    className={cn(
                      'flex h-6 w-6 items-center justify-center self-start rounded-full text-xs font-medium',
                      isToday ? 'bg-forest-700 text-white' : inMonth ? 'text-slate-700' : 'text-slate-400',
                    )}
                  >
                    {date.getDate()}
                  </span>
                  {dayEvents.slice(0, MAX_CHIPS).map((event) => (
                    <span key={event.id} className="truncate rounded bg-forest-100 px-1.5 py-0.5 text-[11px] font-medium text-forest-800">
                      {formatTime(event.scheduled_at)} {event.draft_title}
                    </span>
                  ))}
                  {dayEvents.length > MAX_CHIPS && (
                    <span className="px-1 text-[11px] font-medium text-slate-500">+{dayEvents.length - MAX_CHIPS} more</span>
                  )}
                </button>
              )
            })}
          </div>
        </Card>

        <Card className="self-start">
          <CardHeader
            title={selected.toLocaleDateString(undefined, { weekday: 'long', month: 'long', day: 'numeric' })}
            description={selectedEvents.length ? `${selectedEvents.length} scheduled` : 'Nothing scheduled'}
          />
          {selectedEvents.length === 0 ? (
            <div className="p-5 text-sm text-slate-500">
              <p>No content is scheduled for this day.</p>
              <Button className="mt-4" variant="secondary" size="sm" icon={<CalendarPlus className="h-4 w-4" />} onClick={openScheduleDialog}>
                Schedule content
              </Button>
            </div>
          ) : (
            <ul className="divide-y divide-slate-100">
              {selectedEvents.map((event) => {
                const Icon = TYPE_ICON[event.content_type]
                return (
                  <li key={event.id} className="space-y-3 p-5">
                    <div className="flex items-start gap-3">
                      <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-forest-50 text-forest-700">
                        <Icon className="h-4 w-4" />
                      </span>
                      <div className="min-w-0">
                        <p className="truncate text-sm font-semibold text-slate-900">{event.draft_title}</p>
                        <p className="text-xs text-slate-500">
                          {formatTime(event.scheduled_at)} · {CONTENT_TYPE_LABEL[event.content_type]} · {event.brand_name}
                        </p>
                      </div>
                    </div>
                    <div className="flex flex-wrap gap-2">
                      <Link to={`/content/${event.draft_id}`}>
                        <Button variant="secondary" size="sm" icon={<ExternalLink className="h-3.5 w-3.5" />}>
                          Open
                        </Button>
                      </Link>
                      <Button variant="secondary" size="sm" icon={<Pencil className="h-3.5 w-3.5" />} onClick={() => setRescheduling(event)}>
                        Reschedule
                      </Button>
                      <Button variant="ghost" size="sm" icon={<X className="h-3.5 w-3.5" />} onClick={() => setCancelling(event)}>
                        Cancel
                      </Button>
                    </div>
                  </li>
                )
              })}
            </ul>
          )}
        </Card>
      </div>

      <ScheduleModal
        open={scheduleOpen}
        title="Schedule content"
        description="Only approved content can be scheduled."
        submitLabel="Schedule"
        initialDate={defaultScheduleDate(selected)}
        canSubmit={pickedDraftId !== ''}
        onClose={() => setScheduleOpen(false)}
        onSubmit={async (iso) => {
          if (pickedDraftId === '') throw new Error('Choose the content to schedule.')
          await api.schedule(pickedDraftId, iso)
          toast.success('Scheduled on the calendar.')
          setScheduleOpen(false)
          reload()
          reloadApproved()
        }}
      >
        {approvedItems.length === 0 ? (
          <InlineAlert tone="info">
            There is no approved content waiting to be scheduled. Content becomes available here after a reviewer approves it.
          </InlineAlert>
        ) : (
          <SelectField
            label="Content"
            required
            value={pickedDraftId}
            onChange={(e) => setPickedDraftId(e.target.value ? Number(e.target.value) : '')}
          >
            {approvedItems.map((item) => (
              <option key={item.id} value={item.id}>
                {item.title} ({CONTENT_TYPE_LABEL[item.content_type]})
              </option>
            ))}
          </SelectField>
        )}
      </ScheduleModal>

      <ScheduleModal
        open={rescheduling !== null}
        title="Reschedule"
        description={rescheduling?.draft_title}
        submitLabel="Save new time"
        initialDate={rescheduling ? new Date(rescheduling.scheduled_at) : new Date()}
        onClose={() => setRescheduling(null)}
        onSubmit={async (iso) => {
          if (!rescheduling) return
          await api.reschedule(rescheduling.id, iso)
          toast.success('Schedule updated.')
          setRescheduling(null)
          reload()
        }}
      />

      <ConfirmModal
        open={cancelling !== null}
        title="Cancel this schedule?"
        message={`"${cancelling?.draft_title ?? ''}" will be removed from the calendar and go back to Approved. You can schedule it again later.`}
        confirmLabel="Cancel schedule"
        loading={cancelBusy}
        onConfirm={() => void confirmCancel()}
        onClose={() => setCancelling(null)}
      />
    </div>
  )
}
