import { Copy, Eye, FileClock, Pencil, RotateCcw, Save, Send } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useToast } from '../app/ToastContext'
import { EDITABLE_STATUSES, cn, errorMessage, wordCount } from '../lib/utils'
import { api } from '../services/api'
import type { Draft } from '../types'
import MarkdownPreview from './MarkdownPreview'
import { Button, Card, ConfirmModal, InlineAlert, Modal } from './ui'

interface DraftEditorProps {
  draft: Draft
  /** False for reviewers: the content is shown read-only. */
  canEdit: boolean
  onChange: (draft: Draft) => void
}

/** Editor for one draft: edit/preview tabs, save, restore the original AI text, and submit for review. */
export default function DraftEditor({ draft, canEdit, onChange }: DraftEditorProps) {
  const toast = useToast()
  const [title, setTitle] = useState(draft.title)
  const [content, setContent] = useState(draft.final_content)
  const [tab, setTab] = useState<'edit' | 'preview'>('edit')
  const [saving, setSaving] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [confirmSubmit, setConfirmSubmit] = useState(false)
  const [showOriginal, setShowOriginal] = useState(false)

  useEffect(() => {
    setTitle(draft.title)
    setContent(draft.final_content)
  }, [draft.id, draft.title, draft.final_content])

  const editable = canEdit && EDITABLE_STATUSES.includes(draft.status)
  const dirty = title.trim() !== draft.title || content !== draft.final_content
  const changedFromOriginal = content !== draft.generated_content
  const activeTab = editable ? tab : 'preview'

  const save = async (): Promise<Draft | null> => {
    if (!title.trim() || !content.trim()) {
      toast.error('The title and content cannot be empty.')
      return null
    }
    setSaving(true)
    try {
      const updated = await api.updateContent(draft.id, { title: title.trim(), final_content: content })
      onChange(updated)
      toast.success('Changes saved.')
      return updated
    } catch (err) {
      toast.error(errorMessage(err))
      return null
    } finally {
      setSaving(false)
    }
  }

  const submitForReview = async () => {
    setSubmitting(true)
    try {
      if (dirty) {
        const saved = await save()
        if (!saved) return
      }
      const updated = await api.submitForReview(draft.id)
      onChange(updated)
      toast.success('Submitted for review.')
      setConfirmSubmit(false)
    } catch (err) {
      toast.error(errorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(content)
      toast.success('Copied to clipboard.')
    } catch {
      toast.error('Could not copy. Select the text and copy it manually.')
    }
  }

  return (
    <Card>
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 px-5 py-3">
        <div className="inline-flex rounded-lg bg-slate-100 p-0.5" role="tablist" aria-label="Editor view">
          {editable && (
            <button
              type="button"
              role="tab"
              aria-selected={activeTab === 'edit'}
              onClick={() => setTab('edit')}
              className={cn(
                'flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium',
                activeTab === 'edit' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-500 hover:text-slate-700',
              )}
            >
              <Pencil className="h-3.5 w-3.5" /> Edit
            </button>
          )}
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === 'preview'}
            onClick={() => setTab('preview')}
            className={cn(
              'flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium',
              activeTab === 'preview' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-500 hover:text-slate-700',
            )}
          >
            <Eye className="h-3.5 w-3.5" /> Preview
          </button>
        </div>
        <div className="flex items-center gap-1">
          <Button variant="ghost" size="sm" icon={<FileClock className="h-4 w-4" />} onClick={() => setShowOriginal(true)}>
            Original AI text
          </Button>
          <Button variant="ghost" size="sm" icon={<Copy className="h-4 w-4" />} onClick={copy}>
            Copy
          </Button>
        </div>
      </div>

      <div className="p-5">
        {!editable && canEdit && (
          <div className="mb-4">
            <InlineAlert tone="info">
              This content is {draft.status === 'IN_REVIEW' ? 'waiting for review' : draft.status.toLowerCase().replace('_', ' ')}{' '}
              and is locked for editing.
            </InlineAlert>
          </div>
        )}

        {editable ? (
          <div className="mb-4">
            <label htmlFor="draft-title" className="mb-1.5 block text-sm font-medium text-slate-700">
              Title
            </label>
            <input
              id="draft-title"
              value={title}
              maxLength={200}
              onChange={(e) => setTitle(e.target.value)}
              className="block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm shadow-sm focus:border-forest-600 focus:outline-none focus:ring-2 focus:ring-forest-600/20"
            />
          </div>
        ) : (
          <h2 className="mb-4 text-lg font-semibold text-slate-900">{draft.title}</h2>
        )}

        {activeTab === 'edit' ? (
          <textarea
            aria-label="Content"
            value={content}
            onChange={(e) => setContent(e.target.value)}
            rows={20}
            className="block min-h-[22rem] w-full resize-y rounded-lg border border-slate-300 p-4 font-mono text-sm leading-6 text-slate-800 shadow-sm focus:border-forest-600 focus:outline-none focus:ring-2 focus:ring-forest-600/20"
          />
        ) : (
          <div className="min-h-[22rem] rounded-lg border border-slate-200 bg-slate-50/50 p-5">
            <MarkdownPreview text={editable ? content : draft.final_content} />
          </div>
        )}

        <div className="mt-2 flex items-center justify-between text-xs text-slate-500">
          <span>
            {wordCount(editable ? content : draft.final_content)} words · {(editable ? content : draft.final_content).length} characters
          </span>
          {editable && dirty && <span className="font-medium text-amber-600">Unsaved changes</span>}
        </div>
      </div>

      {editable && (
        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 bg-slate-50/60 px-5 py-3">
          <Button
            variant="ghost"
            size="sm"
            icon={<RotateCcw className="h-4 w-4" />}
            disabled={!changedFromOriginal}
            onClick={() => {
              setContent(draft.generated_content)
              toast.success('Original AI text restored. Save to keep it.')
            }}
          >
            Restore original
          </Button>
          <div className="flex items-center gap-2">
            <Button variant="secondary" icon={<Save className="h-4 w-4" />} onClick={() => void save()} loading={saving} disabled={!dirty}>
              Save changes
            </Button>
            <Button icon={<Send className="h-4 w-4" />} onClick={() => setConfirmSubmit(true)}>
              Submit for review
            </Button>
          </div>
        </div>
      )}

      <ConfirmModal
        open={confirmSubmit}
        title="Submit for review?"
        message={
          dirty
            ? 'Your unsaved changes will be saved first. While the content is in review it cannot be edited.'
            : 'While the content is in review it cannot be edited. A reviewer will approve it or request changes.'
        }
        confirmLabel="Submit"
        danger={false}
        loading={submitting}
        onConfirm={() => void submitForReview()}
        onClose={() => setConfirmSubmit(false)}
      />

      <Modal open={showOriginal} onClose={() => setShowOriginal(false)} title="Original AI output" description="Exactly what the model generated. It is never changed by your edits." size="lg">
        <pre className="whitespace-pre-wrap rounded-lg bg-slate-50 p-4 font-mono text-sm leading-6 text-slate-700">{draft.generated_content}</pre>
      </Modal>
    </Card>
  )
}
