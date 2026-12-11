import { Palette, Pencil, Plus, Trash2 } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { useToast } from '../app/ToastContext'
import {
  Badge,
  Button,
  Card,
  ConfirmModal,
  EmptyState,
  InlineAlert,
  Modal,
  PageHeader,
  Skeleton,
  TextAreaField,
  TextField,
} from '../components/ui'
import { useFetch } from '../hooks/useFetch'
import { errorMessage, formatDate } from '../lib/utils'
import { api } from '../services/api'
import type { Brand, BrandInput } from '../types'

const EMPTY_BRAND: BrandInput = {
  brand_name: '',
  industry: '',
  description: '',
  brand_voice: '',
  personality: '',
  target_audience: '',
  writing_style: '',
  preferred_words: '',
  avoided_words: '',
}

function toInput(brand: Brand): BrandInput {
  return {
    brand_name: brand.brand_name,
    industry: brand.industry,
    description: brand.description,
    brand_voice: brand.brand_voice,
    personality: brand.personality,
    target_audience: brand.target_audience,
    writing_style: brand.writing_style,
    preferred_words: brand.preferred_words,
    avoided_words: brand.avoided_words,
  }
}

function BrandForm({
  open,
  brand,
  onClose,
  onSaved,
}: {
  open: boolean
  brand: Brand | null
  onClose: () => void
  onSaved: (brand: Brand) => void
}) {
  const [form, setForm] = useState<BrandInput>(EMPTY_BRAND)
  const [error, setError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)
  const [lastKey, setLastKey] = useState<string>('')

  // Reset the form whenever the dialog is opened for a different brand (or for "new").
  const key = open ? String(brand?.id ?? 'new') : ''
  if (key !== lastKey) {
    setLastKey(key)
    if (open) {
      setForm(brand ? toInput(brand) : EMPTY_BRAND)
      setError(null)
    }
  }

  const set = (field: keyof BrandInput) => (e: { target: { value: string } }) =>
    setForm((current) => ({ ...current, [field]: e.target.value }))

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    setSaving(true)
    setError(null)
    try {
      const saved = brand ? await api.updateBrand(brand.id, form) : await api.createBrand(form)
      onSaved(saved)
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  return (
    <Modal
      open={open}
      onClose={onClose}
      size="lg"
      title={brand ? 'Edit brand voice' : 'New brand voice'}
      description="This profile is used in every prompt, so the AI writes in your brand's voice."
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={saving}>
            Cancel
          </Button>
          <Button type="submit" form="brand-form" loading={saving}>
            {brand ? 'Save changes' : 'Create brand'}
          </Button>
        </>
      }
    >
      <form id="brand-form" onSubmit={submit} className="space-y-4">
        {error && <InlineAlert>{error}</InlineAlert>}
        <div className="grid gap-4 sm:grid-cols-2">
          <TextField label="Brand name" required maxLength={120} value={form.brand_name} onChange={set('brand_name')} placeholder="TechPro" />
          <TextField label="Industry" maxLength={120} value={form.industry} onChange={set('industry')} placeholder="Technology" />
        </div>
        <TextAreaField
          label="Description"
          rows={2}
          value={form.description}
          onChange={set('description')}
          placeholder="What does the brand do and who is it for?"
        />
        <div className="grid gap-4 sm:grid-cols-2">
          <TextField label="Brand voice" required maxLength={200} value={form.brand_voice} onChange={set('brand_voice')} placeholder="Professional" hint="The permanent identity of the brand." />
          <TextField label="Personality" maxLength={200} value={form.personality} onChange={set('personality')} placeholder="Friendly" />
        </div>
        <TextField label="Target audience" maxLength={300} value={form.target_audience} onChange={set('target_audience')} placeholder="Students" />
        <TextAreaField label="Writing style" rows={2} value={form.writing_style} onChange={set('writing_style')} placeholder="Simple and informative" />
        <div className="grid gap-4 sm:grid-cols-2">
          <TextAreaField label="Preferred words" rows={2} value={form.preferred_words} onChange={set('preferred_words')} placeholder="innovative, reliable" hint="Used naturally where they fit." />
          <TextAreaField label="Words to avoid" rows={2} value={form.avoided_words} onChange={set('avoided_words')} placeholder="cheap, outdated" hint="The AI is told never to use these." />
        </div>
      </form>
    </Modal>
  )
}

export default function BrandVoice() {
  const toast = useToast()
  const { data: brands, loading, error, reload } = useFetch(() => api.listBrands(), [])
  const [editing, setEditing] = useState<Brand | null>(null)
  const [formOpen, setFormOpen] = useState(false)
  const [deleting, setDeleting] = useState<Brand | null>(null)
  const [deleteBusy, setDeleteBusy] = useState(false)

  const openNew = () => {
    setEditing(null)
    setFormOpen(true)
  }

  const confirmDelete = async () => {
    if (!deleting) return
    setDeleteBusy(true)
    try {
      await api.deleteBrand(deleting.id)
      toast.success(`"${deleting.brand_name}" deleted.`)
      setDeleting(null)
      reload()
    } catch (err) {
      toast.error(errorMessage(err))
      setDeleting(null)
    } finally {
      setDeleteBusy(false)
    }
  }

  return (
    <div>
      <PageHeader
        title="Brand Voice"
        description="Define how each brand sounds. The AI follows these profiles when it writes."
        actions={
          <Button icon={<Plus className="h-4 w-4" />} onClick={openNew}>
            New brand
          </Button>
        }
      />

      {error && (
        <div className="mb-6">
          <InlineAlert action={<Button size="sm" variant="secondary" onClick={reload}>Retry</Button>}>{error}</InlineAlert>
        </div>
      )}

      {loading && !brands ? (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {[0, 1, 2].map((i) => (
            <Skeleton key={i} className="h-56" />
          ))}
        </div>
      ) : brands && brands.length === 0 ? (
        <Card>
          <EmptyState
            icon={<Palette className="h-6 w-6" />}
            title="Create your first brand voice"
            description="A brand profile tells the AI your voice, personality, audience and vocabulary, so every piece stays on-brand."
            action={
              <Button icon={<Plus className="h-4 w-4" />} onClick={openNew}>
                New brand
              </Button>
            }
          />
        </Card>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {brands?.map((brand) => (
            <Card key={brand.id} className="flex flex-col p-5 transition-colors hover:border-slate-300">
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <h2 className="truncate text-base font-semibold text-slate-900">{brand.brand_name}</h2>
                  <p className="truncate text-sm text-slate-500">{brand.industry || 'No industry set'}</p>
                </div>
                <div className="flex shrink-0 gap-1">
                  <button
                    type="button"
                    className="rounded-md p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
                    aria-label={`Edit ${brand.brand_name}`}
                    onClick={() => {
                      setEditing(brand)
                      setFormOpen(true)
                    }}
                  >
                    <Pencil className="h-4 w-4" />
                  </button>
                  <button
                    type="button"
                    className="rounded-md p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                    aria-label={`Delete ${brand.brand_name}`}
                    onClick={() => setDeleting(brand)}
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>

              <div className="mt-3 flex flex-wrap gap-1.5">
                <Badge className="bg-forest-50 text-forest-700 ring-forest-200">{brand.brand_voice}</Badge>
                {brand.personality && <Badge>{brand.personality}</Badge>}
              </div>

              <dl className="mt-4 flex-1 space-y-2 text-sm">
                {brand.target_audience && (
                  <div>
                    <dt className="text-xs font-medium text-slate-500">Audience</dt>
                    <dd className="text-slate-700">{brand.target_audience}</dd>
                  </div>
                )}
                {brand.writing_style && (
                  <div>
                    <dt className="text-xs font-medium text-slate-500">Writing style</dt>
                    <dd className="line-clamp-2 text-slate-700">{brand.writing_style}</dd>
                  </div>
                )}
                {brand.preferred_words && (
                  <div>
                    <dt className="text-xs font-medium text-slate-500">Prefers</dt>
                    <dd className="line-clamp-1 text-emerald-700">{brand.preferred_words}</dd>
                  </div>
                )}
                {brand.avoided_words && (
                  <div>
                    <dt className="text-xs font-medium text-slate-500">Avoids</dt>
                    <dd className="line-clamp-1 text-rose-700">{brand.avoided_words}</dd>
                  </div>
                )}
              </dl>
              <p className="mt-4 border-t border-slate-100 pt-3 text-xs text-slate-400">Updated {formatDate(brand.updated_at)}</p>
            </Card>
          ))}
        </div>
      )}

      <BrandForm
        open={formOpen}
        brand={editing}
        onClose={() => setFormOpen(false)}
        onSaved={(saved) => {
          toast.success(editing ? `"${saved.brand_name}" updated.` : `"${saved.brand_name}" created.`)
          setFormOpen(false)
          reload()
        }}
      />

      <ConfirmModal
        open={deleting !== null}
        title="Delete brand?"
        message={`"${deleting?.brand_name ?? ''}" will be permanently deleted. Brands that already have content cannot be deleted.`}
        confirmLabel="Delete"
        loading={deleteBusy}
        onConfirm={() => void confirmDelete()}
        onClose={() => setDeleting(null)}
      />
    </div>
  )
}
