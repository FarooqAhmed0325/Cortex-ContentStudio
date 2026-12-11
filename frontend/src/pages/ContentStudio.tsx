import { ArrowRight, FileText, Hash, Megaphone, Palette, PenLine, Wand2, type LucideIcon } from 'lucide-react'
import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { useToast } from '../app/ToastContext'
import DraftEditor from '../components/DraftEditor'
import {
  Button,
  Card,
  CardHeader,
  EmptyState,
  InlineAlert,
  PageHeader,
  SelectField,
  Skeleton,
  TextAreaField,
  TextField,
} from '../components/ui'
import { useFetch } from '../hooks/useFetch'
import { AD_PLATFORMS, CAPTION_PLATFORMS, CONTENT_TYPES, TONES, cn, errorMessage } from '../lib/utils'
import { api } from '../services/api'
import type { ContentType, Draft, GeneratePayload, HashtagPreference, Tone } from '../types'

const TYPE_ICON: Record<ContentType, LucideIcon> = { blog: FileText, advertisement: Megaphone, caption: Hash }

const TOPIC_LABEL: Record<ContentType, { label: string; placeholder: string }> = {
  blog: { label: 'Topic', placeholder: 'Benefits of Artificial Intelligence' },
  advertisement: { label: 'Product or service', placeholder: 'Noise-cancelling headphones' },
  caption: { label: 'Subject or product', placeholder: 'Our new spring collection' },
}

const optional = (value: string): string | undefined => (value.trim() ? value.trim() : undefined)

export default function ContentStudio() {
  const toast = useToast()
  const { data: brands, loading: brandsLoading, error: brandsError, reload } = useFetch(() => api.listBrands(), [])

  const [brandId, setBrandId] = useState<number | ''>('')
  const [contentType, setContentType] = useState<ContentType>('blog')
  const [tone, setTone] = useState<Tone>('professional')
  const [topic, setTopic] = useState('')
  const [productDescription, setProductDescription] = useState('')
  const [audience, setAudience] = useState('')
  const [instructions, setInstructions] = useState('')
  // blog
  const [wordCountValue, setWordCountValue] = useState('800')
  const [keywords, setKeywords] = useState('')
  // advertisement
  const [objective, setObjective] = useState('')
  const [callToAction, setCallToAction] = useState('')
  // ad + caption
  const [platform, setPlatform] = useState('')
  // caption
  const [hashtags, setHashtags] = useState<HashtagPreference>('few')

  const [generating, setGenerating] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [draft, setDraft] = useState<Draft | null>(null)
  const resultRef = useRef<HTMLDivElement>(null)

  // Preselect the first brand once brands load.
  useEffect(() => {
    if (brands && brands.length > 0 && brandId === '') setBrandId(brands[0].id)
  }, [brands, brandId])

  // Different content types use different platform lists.
  useEffect(() => {
    setPlatform('')
  }, [contentType])

  const selectedBrand = brands?.find((b) => b.id === brandId) ?? null

  const onGenerate = async (event: FormEvent) => {
    event.preventDefault()
    if (brandId === '') {
      setError('Choose a brand first.')
      return
    }
    const payload: GeneratePayload = {
      brand_id: brandId,
      content_type: contentType,
      tone,
      topic: topic.trim(),
      product_description: optional(productDescription),
      audience: optional(audience),
      additional_instructions: optional(instructions),
    }
    if (contentType === 'blog') {
      payload.word_count = Number(wordCountValue) || 800
      payload.keywords = optional(keywords)
    } else if (contentType === 'advertisement') {
      payload.objective = optional(objective)
      payload.platform = optional(platform)
      payload.call_to_action = optional(callToAction)
    } else {
      payload.platform = optional(platform)
      payload.hashtag_preference = hashtags
      payload.call_to_action = optional(callToAction)
    }

    setError(null)
    setGenerating(true)
    setDraft(null)
    window.setTimeout(() => resultRef.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' }), 50)
    try {
      const created = await api.generate(payload)
      setDraft(created)
      toast.success('Draft generated and saved.')
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setGenerating(false)
    }
  }

  if (brandsLoading && !brands) {
    return (
      <div>
        <PageHeader title="Content Studio" />
        <Skeleton className="h-96" />
      </div>
    )
  }

  if (brandsError) {
    return (
      <div>
        <PageHeader title="Content Studio" />
        <InlineAlert action={<Button size="sm" variant="secondary" onClick={reload}>Retry</Button>}>{brandsError}</InlineAlert>
      </div>
    )
  }

  if (brands && brands.length === 0) {
    return (
      <div>
        <PageHeader title="Content Studio" />
        <Card>
          <EmptyState
            icon={<Palette className="h-6 w-6" />}
            title="Create a brand voice first"
            description="The studio writes in your brand's voice, so it needs at least one brand profile."
            action={
              <Link to="/brands">
                <Button icon={<ArrowRight className="h-4 w-4" />}>Create a brand</Button>
              </Link>
            }
          />
        </Card>
      </div>
    )
  }

  const topicMeta = TOPIC_LABEL[contentType]

  return (
    <div>
      <PageHeader title="Content Studio" description="Create a first draft from a brand voice, content type and tone." />

      <div className="grid gap-6 xl:grid-cols-5">
        <form onSubmit={onGenerate} className="space-y-5 xl:col-span-2">
          <Card>
            <CardHeader title="1. Brand and content type" />
            <div className="space-y-4 p-5">
              <SelectField label="Brand" required value={brandId} onChange={(e) => setBrandId(e.target.value ? Number(e.target.value) : '')}>
                {brands?.map((brand) => (
                  <option key={brand.id} value={brand.id}>
                    {brand.brand_name}
                  </option>
                ))}
              </SelectField>

              {selectedBrand && (
                <div className="rounded-lg bg-slate-50 px-3 py-2 text-xs text-slate-600">
                  <span className="font-medium text-slate-800">Voice:</span> {selectedBrand.brand_voice}
                  {selectedBrand.personality && <> · <span className="font-medium text-slate-800">Personality:</span> {selectedBrand.personality}</>}
                  {selectedBrand.target_audience && <> · <span className="font-medium text-slate-800">Audience:</span> {selectedBrand.target_audience}</>}
                </div>
              )}

              <div>
                <span className="mb-1.5 block text-sm font-medium text-slate-700">Content type</span>
                <div className="grid grid-cols-3 gap-2" role="radiogroup" aria-label="Content type">
                  {CONTENT_TYPES.map(({ value, label }) => {
                    const Icon = TYPE_ICON[value]
                    const active = contentType === value
                    return (
                      <button
                        key={value}
                        type="button"
                        role="radio"
                        aria-checked={active}
                        onClick={() => setContentType(value)}
                        className={cn(
                          'flex flex-col items-center gap-1.5 rounded-lg border px-2 py-3 text-xs font-medium transition-colors',
                          active ? 'border-forest-700 bg-forest-50 text-forest-800 ring-1 ring-forest-700' : 'border-slate-200 text-slate-600 hover:bg-slate-50',
                        )}
                      >
                        <Icon className="h-5 w-5" />
                        {label}
                      </button>
                    )
                  })}
                </div>
              </div>
            </div>
          </Card>

          <Card>
            <CardHeader title="2. Tone" description="Adjusts this piece only. The brand voice stays the same." />
            <div className="flex flex-wrap gap-2 p-5" role="radiogroup" aria-label="Tone">
              {TONES.map(({ value, label }) => (
                <button
                  key={value}
                  type="button"
                  role="radio"
                  aria-checked={tone === value}
                  onClick={() => setTone(value)}
                  className={cn(
                    'rounded-md border px-3 py-1.5 text-sm font-medium transition-colors',
                    tone === value ? 'border-forest-700 bg-forest-700 text-white' : 'border-slate-200 text-slate-600 hover:bg-slate-50',
                  )}
                >
                  {label}
                </button>
              ))}
            </div>
          </Card>

          <Card>
            <CardHeader title="3. Details" />
            <div className="space-y-4 p-5">
              <TextField
                label={topicMeta.label}
                required
                minLength={3}
                maxLength={500}
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                placeholder={topicMeta.placeholder}
              />
              <TextAreaField
                label="Product or service description"
                rows={2}
                maxLength={2000}
                value={productDescription}
                onChange={(e) => setProductDescription(e.target.value)}
                placeholder="Optional context the AI should know."
              />
              <TextField
                label="Target audience"
                maxLength={300}
                value={audience}
                onChange={(e) => setAudience(e.target.value)}
                placeholder={selectedBrand?.target_audience ? `Defaults to: ${selectedBrand.target_audience}` : 'Who is this for?'}
              />

              {contentType === 'blog' && (
                <div className="grid gap-4 sm:grid-cols-2">
                  <TextField
                    label="Word count"
                    type="number"
                    min={100}
                    max={3000}
                    step={50}
                    value={wordCountValue}
                    onChange={(e) => setWordCountValue(e.target.value)}
                    hint="100 to 3000 words"
                  />
                  <TextField label="Keywords" maxLength={300} value={keywords} onChange={(e) => setKeywords(e.target.value)} placeholder="AI, automation" />
                </div>
              )}

              {contentType === 'advertisement' && (
                <>
                  <TextField label="Advertising objective" maxLength={200} value={objective} onChange={(e) => setObjective(e.target.value)} placeholder="Drive sign-ups" />
                  <div className="grid gap-4 sm:grid-cols-2">
                    <SelectField label="Platform" value={platform} onChange={(e) => setPlatform(e.target.value)}>
                      <option value="">Any platform</option>
                      {AD_PLATFORMS.map((p) => (
                        <option key={p}>{p}</option>
                      ))}
                    </SelectField>
                    <TextField label="Call to action" maxLength={200} value={callToAction} onChange={(e) => setCallToAction(e.target.value)} placeholder="Shop now" />
                  </div>
                </>
              )}

              {contentType === 'caption' && (
                <>
                  <div className="grid gap-4 sm:grid-cols-2">
                    <SelectField label="Social media platform" value={platform} onChange={(e) => setPlatform(e.target.value)}>
                      <option value="">Any platform</option>
                      {CAPTION_PLATFORMS.map((p) => (
                        <option key={p}>{p}</option>
                      ))}
                    </SelectField>
                    <SelectField label="Hashtags" value={hashtags} onChange={(e) => setHashtags(e.target.value as HashtagPreference)}>
                      <option value="none">None</option>
                      <option value="few">A few (3-5)</option>
                      <option value="many">Many (8-12)</option>
                    </SelectField>
                  </div>
                  <TextField label="Call to action" maxLength={200} value={callToAction} onChange={(e) => setCallToAction(e.target.value)} placeholder="Link in bio" />
                </>
              )}

              <TextAreaField
                label="Additional instructions"
                rows={3}
                maxLength={2000}
                value={instructions}
                onChange={(e) => setInstructions(e.target.value)}
                placeholder="Anything else the writer should keep in mind."
              />
            </div>
          </Card>

          <Button type="submit" size="md" loading={generating} icon={<Wand2 className="h-4 w-4" />} className="w-full py-2.5">
            {generating ? 'Generating...' : 'Generate content'}
          </Button>
        </form>

        <div className="xl:col-span-3" ref={resultRef}>
          {error && (
            <div className="mb-4">
              <InlineAlert>{error}</InlineAlert>
            </div>
          )}

          {generating ? (
            <Card className="p-6">
              <div className="mb-6 flex items-center gap-3">
                <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-slate-100">
                  <PenLine className="h-5 w-5 text-forest-700" />
                </span>
                <div>
                  <p className="text-sm font-semibold text-slate-900">Writing your {contentType}...</p>
                  <p className="text-xs text-slate-500">Applying {selectedBrand?.brand_name}'s voice with a {tone} tone. This can take up to a minute.</p>
                </div>
              </div>
              <div className="space-y-3">
                <Skeleton className="h-7 w-2/3" />
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-4 w-5/6" />
                <Skeleton className="mt-6 h-6 w-1/2" />
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-4 w-4/6" />
              </div>
            </Card>
          ) : draft ? (
            <div className="space-y-3">
              <DraftEditor draft={draft} canEdit onChange={setDraft} />
              <p className="text-right text-sm">
                <Link to={`/content/${draft.id}`} className="font-medium text-forest-700 hover:text-forest-800">
                  Open in full editor →
                </Link>
              </p>
            </div>
          ) : (
            <Card>
              <EmptyState
                icon={<PenLine className="h-6 w-6" />}
                title="Your content will appear here"
                description="Fill in the details and press Generate. The result is saved as a draft you can edit, submit for review and schedule."
              />
            </Card>
          )}
        </div>
      </div>
    </div>
  )
}
