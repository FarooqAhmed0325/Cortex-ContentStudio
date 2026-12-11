import { useEffect, useState, type FormEvent, type ReactNode } from 'react'
import { errorMessage, toDatetimeLocal } from '../lib/utils'
import { Button, InlineAlert, Modal, TextField } from './ui'

interface ScheduleModalProps {
  open: boolean
  title: string
  description?: string
  submitLabel: string
  /** Initial date/time shown in the picker (local time). */
  initialDate: Date
  /** Optional extra fields, e.g. a content picker. */
  children?: ReactNode
  /** Extra condition that must hold before the form can be submitted. */
  canSubmit?: boolean
  /** Receives an ISO 8601 UTC timestamp. Throw to show an error in the dialog. */
  onSubmit: (isoUtc: string) => Promise<void>
  onClose: () => void
}

const TIME_ZONE = Intl.DateTimeFormat().resolvedOptions().timeZone

export default function ScheduleModal({
  open,
  title,
  description,
  submitLabel,
  initialDate,
  children,
  canSubmit = true,
  onSubmit,
  onClose,
}: ScheduleModalProps) {
  const [value, setValue] = useState(toDatetimeLocal(initialDate))
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    if (open) {
      setValue(toDatetimeLocal(initialDate))
      setError(null)
    }
    // Only reset when the dialog opens.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open])

  const handle = async (event: FormEvent) => {
    event.preventDefault()
    const picked = new Date(value)
    if (Number.isNaN(picked.getTime())) {
      setError('Choose a valid date and time.')
      return
    }
    if (picked.getTime() <= Date.now()) {
      setError('Choose a time in the future.')
      return
    }
    setError(null)
    setSubmitting(true)
    try {
      await onSubmit(picked.toISOString())
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <Modal
      open={open}
      title={title}
      description={description}
      onClose={onClose}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={submitting}>
            Cancel
          </Button>
          <Button type="submit" form="schedule-form" loading={submitting} disabled={!canSubmit}>
            {submitLabel}
          </Button>
        </>
      }
    >
      <form id="schedule-form" onSubmit={handle} className="space-y-4">
        {error && <InlineAlert>{error}</InlineAlert>}
        {children}
        <TextField
          label="Date and time"
          type="datetime-local"
          required
          value={value}
          onChange={(e) => setValue(e.target.value)}
          hint={`Shown in your local time zone (${TIME_ZONE}). Saved internally as UTC.`}
        />
      </form>
    </Modal>
  )
}
