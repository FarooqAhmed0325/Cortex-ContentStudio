import type { ContentType, DraftStatus, Role, Tone } from '../types'

export const ROLE_LABEL: Record<Role, string> = {
  platform_admin: 'Platform Admin',
  owner: 'Organization Owner',
  marketer: 'Marketer',
  reviewer: 'Content Reviewer',
}

export function cn(...parts: Array<string | false | null | undefined>): string {
  return parts.filter(Boolean).join(' ')
}

export function errorMessage(error: unknown): string {
  if (error instanceof Error) return error.message
  return 'Something went wrong. Please try again.'
}

export const CONTENT_TYPES: Array<{ value: ContentType; label: string; description: string }> = [
  { value: 'blog', label: 'Blog article', description: 'Long-form, SEO-friendly articles' },
  { value: 'advertisement', label: 'Advertisement', description: 'Persuasive ad copy for a platform' },
  { value: 'caption', label: 'Social caption', description: 'Short, scroll-stopping captions' },
]

export const CONTENT_TYPE_LABEL: Record<ContentType, string> = {
  blog: 'Blog',
  advertisement: 'Advertisement',
  caption: 'Caption',
}

export const TONES: Array<{ value: Tone; label: string }> = [
  { value: 'professional', label: 'Professional' },
  { value: 'friendly', label: 'Friendly' },
  { value: 'formal', label: 'Formal' },
  { value: 'persuasive', label: 'Persuasive' },
  { value: 'informative', label: 'Informative' },
  { value: 'creative', label: 'Creative' },
  { value: 'humorous', label: 'Humorous' },
]

export const TONE_LABEL: Record<Tone, string> = Object.fromEntries(
  TONES.map((t) => [t.value, t.label]),
) as Record<Tone, string>

export const STATUS_META: Record<DraftStatus, { label: string; className: string }> = {
  DRAFT: { label: 'Draft', className: 'bg-slate-100 text-slate-700 ring-slate-200' },
  IN_REVIEW: { label: 'In review', className: 'bg-amber-50 text-amber-700 ring-amber-200' },
  REVISION_REQUESTED: { label: 'Revision requested', className: 'bg-rose-50 text-rose-700 ring-rose-200' },
  APPROVED: { label: 'Approved', className: 'bg-emerald-50 text-emerald-700 ring-emerald-200' },
  SCHEDULED: { label: 'Scheduled', className: 'bg-forest-50 text-forest-700 ring-forest-200' },
}

export const STATUS_OPTIONS: DraftStatus[] = ['DRAFT', 'IN_REVIEW', 'REVISION_REQUESTED', 'APPROVED', 'SCHEDULED']

export const AD_PLATFORMS = ['Google Ads', 'Facebook', 'Instagram', 'LinkedIn', 'X (Twitter)', 'TikTok']
export const CAPTION_PLATFORMS = ['Instagram', 'Facebook', 'LinkedIn', 'X (Twitter)', 'TikTok']

export const EDITABLE_STATUSES: DraftStatus[] = ['DRAFT', 'REVISION_REQUESTED']

export function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' })
}

export function formatDateTime(iso: string): string {
  return new Date(iso).toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  })
}

export function formatTime(iso: string): string {
  return new Date(iso).toLocaleTimeString(undefined, { hour: 'numeric', minute: '2-digit' })
}

/** Value for <input type="datetime-local"> in the user's local time zone. */
export function toDatetimeLocal(date: Date): string {
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`
}

/** Local calendar-day key like 2026-12-08 (used to place events on the calendar grid). */
export function dayKey(date: Date): string {
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
}

export function wordCount(text: string): number {
  const trimmed = text.trim()
  return trimmed ? trimmed.split(/\s+/).length : 0
}
