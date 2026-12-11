import type { ReactNode } from 'react'

/** Renders the small Markdown subset the AI produces (headings, bullets, numbers, bold, paragraphs).
 *  It builds React elements directly instead of injecting HTML, so content can never run scripts. */

function renderInline(text: string): ReactNode[] {
  return text.split(/(\*\*[^*]+\*\*)/g).map((part, index) =>
    part.startsWith('**') && part.endsWith('**') && part.length > 4 ? (
      <strong key={index} className="font-semibold text-slate-900">
        {part.slice(2, -2)}
      </strong>
    ) : (
      <span key={index}>{part}</span>
    ),
  )
}

export default function MarkdownPreview({ text }: { text: string }) {
  const nodes: ReactNode[] = []
  let paragraph: string[] = []
  let list: { ordered: boolean; items: string[] } | null = null

  const flushParagraph = () => {
    if (paragraph.length) {
      const lines = paragraph
      nodes.push(
        <p key={`p${nodes.length}`} className="leading-7 text-slate-700">
          {lines.map((line, i) => (
            <span key={i}>
              {i > 0 && <br />}
              {renderInline(line)}
            </span>
          ))}
        </p>,
      )
      paragraph = []
    }
  }
  const flushList = () => {
    if (list) {
      const Tag = list.ordered ? 'ol' : 'ul'
      nodes.push(
        <Tag key={`l${nodes.length}`} className={`${list.ordered ? 'list-decimal' : 'list-disc'} space-y-1 pl-6 text-slate-700`}>
          {list.items.map((item, i) => (
            <li key={i} className="leading-7">
              {renderInline(item)}
            </li>
          ))}
        </Tag>,
      )
      list = null
    }
  }

  for (const raw of text.replace(/\r\n/g, '\n').split('\n')) {
    const line = raw.trim()
    if (!line) {
      flushParagraph()
      flushList()
      continue
    }
    const heading = /^(#{1,3})\s+(.*)$/.exec(line)
    if (heading) {
      flushParagraph()
      flushList()
      const level = heading[1].length
      const className =
        level === 1
          ? 'text-2xl font-semibold tracking-tight text-slate-900'
          : level === 2
            ? 'pt-2 text-xl font-semibold text-slate-900'
            : 'pt-1 text-lg font-semibold text-slate-900'
      nodes.push(
        level === 1 ? (
          <h1 key={`h${nodes.length}`} className={className}>{renderInline(heading[2])}</h1>
        ) : level === 2 ? (
          <h2 key={`h${nodes.length}`} className={className}>{renderInline(heading[2])}</h2>
        ) : (
          <h3 key={`h${nodes.length}`} className={className}>{renderInline(heading[2])}</h3>
        ),
      )
      continue
    }
    const bullet = /^[-*•]\s+(.*)$/.exec(line)
    const numbered = /^\d+[.)]\s+(.*)$/.exec(line)
    if (bullet || numbered) {
      flushParagraph()
      const ordered = Boolean(numbered)
      if (list && list.ordered !== ordered) flushList()
      if (!list) list = { ordered, items: [] }
      list.items.push((bullet ?? numbered)![1])
      continue
    }
    flushList()
    paragraph.push(line)
  }
  flushParagraph()
  flushList()

  return <div className="space-y-3 text-[15px]">{nodes}</div>
}
