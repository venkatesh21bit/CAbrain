'use client'

import { useEffect, useRef, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import type { ChatMessage, KBDocument, SourceChunk } from '../../lib/types'
import { DocumentViewer } from './DocumentViewer'

interface ChatPanelProps {
  messages: ChatMessage[]
  loading: boolean
  hasDocuments: boolean
  documents: KBDocument[]
  suggestions?: string[]
  onSuggestionClick?: (query: string) => void
}

function SourceCard({
  chunk,
  onOpen,
}: {
  chunk: SourceChunk
  onOpen: (docId: string, page: number) => void
}) {
  const canOpen = Boolean(chunk.doc_id)
  return (
    <div className="rounded border border-border bg-canvas px-3 py-2 text-xs">
      <div className="mb-1 flex items-center justify-between gap-2">
        <span className="truncate font-mono font-semibold text-primary">{chunk.source}</span>
        <div className="flex flex-shrink-0 items-center gap-2">
          <span className="text-muted">p.{chunk.page}</span>
          {canOpen && (
            <button
              onClick={() => onOpen(chunk.doc_id, chunk.page)}
              className="flex items-center gap-1 rounded border border-border px-1.5 py-0.5 text-[10px] font-medium text-muted transition-colors hover:border-primary/50 hover:text-primary"
              title="Open document to this page"
            >
              <svg width="9" height="9" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>
              Open
            </button>
          )}
        </div>
      </div>
      <p className="line-clamp-3 leading-relaxed text-muted">{chunk.content}</p>
    </div>
  )
}

function AssistantMessage({
  msg,
  onOpenSource,
}: {
  msg: ChatMessage
  onOpenSource: (docId: string, page: number) => void
}) {
  return (
    <div className="flex flex-col gap-2">
      {/* Answer bubble */}
      <div className="rounded-lg border border-border bg-panel px-4 py-3">
        <div className="mb-2 flex items-center gap-2">
          <div className="flex h-5 w-5 items-center justify-center rounded-full bg-primary">
            <svg className="h-3 w-3 text-primary-foreground" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2"><path strokeLinecap="round" strokeLinejoin="round" d="M9.813 15.904L9 18.75l-.813-2.846a4.5 4.5 0 00-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 003.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 003.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 00-3.09 3.09z"/></svg>
          </div>
          <span className="text-xs font-semibold text-primary">VJbrain</span>
          {msg.model && (
            <span className="ml-auto font-mono text-[10px] text-muted">{msg.model}</span>
          )}
        </div>
        <div className="prose prose-sm prose-p:leading-relaxed prose-pre:p-0 dark:prose-invert max-w-none text-foreground prose-code:text-primary prose-code:bg-primary/10 prose-code:px-1.5 prose-code:py-0.5 prose-code:rounded prose-code:font-mono prose-code:font-semibold prose-code:before:hidden prose-code:after:hidden">
          <ReactMarkdown>{msg.content}</ReactMarkdown>
        </div>
      </div>

      {/* Source citations */}
      {msg.sources && msg.sources.length > 0 && (
        <div className="pl-2">
          <p className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-muted">
            Sources ({msg.sources.length})
          </p>
          <div className="flex flex-col gap-1.5">
            {msg.sources.map((s, i) => (
              <SourceCard key={i} chunk={s} onOpen={onOpenSource} />
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

function UserMessage({ msg }: { msg: ChatMessage }) {
  return (
    <div className="flex justify-end">
      <div className="max-w-[80%] rounded-lg bg-primary px-4 py-2.5">
        <p className="text-sm text-white leading-relaxed">{msg.content}</p>
      </div>
    </div>
  )
}

function TypingIndicator() {
  return (
    <div className="flex items-center gap-2 px-4 py-3 rounded-lg border border-border bg-panel w-fit">
      <div className="flex h-5 w-5 items-center justify-center rounded-full bg-primary">
        <svg className="h-3 w-3 text-white" fill="currentColor" viewBox="0 0 20 20">
          <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.857-9.809a.75.75 0 00-1.214-.882l-3.483 4.79-1.88-1.88a.75.75 0 10-1.06 1.061l2.5 2.5a.75.75 0 001.137-.089l4-5.5z" clipRule="evenodd" />
        </svg>
      </div>
      <div className="flex gap-1">
        {[0, 1, 2].map((i) => (
          <span
            key={i}
            className="h-1.5 w-1.5 rounded-full bg-muted animate-bounce"
            style={{ animationDelay: `${i * 150}ms` }}
          />
        ))}
      </div>
    </div>
  )
}

export function ChatPanel({ messages, loading, hasDocuments, documents, suggestions = [], onSuggestionClick }: ChatPanelProps) {
  const bottomRef = useRef<HTMLDivElement>(null)
  const [viewerDoc, setViewerDoc] = useState<KBDocument | null>(null)
  const [viewerPage, setViewerPage] = useState(1)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  const handleOpenSource = (docId: string, page: number) => {
    const doc = documents.find((d) => d.id === docId)
    if (doc) { setViewerDoc(doc); setViewerPage(page) }
  }

  if (messages.length === 0 && !loading) {
    const displaySuggestions = suggestions.length > 0 ? suggestions : [
      'List all gate valves in line 20-PL-2001',
      'What is the design pressure for vessel 20-VA50?',
      'Show compliance status for instrument ZS-2002',
    ]
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-4 px-6 text-center">
        <div className="flex h-14 w-14 items-center justify-center rounded-full border border-border bg-panel">
          <svg className="h-7 w-7 text-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5}
              d="M9.813 15.904L9 18.75l-.813-2.846a4.5 4.5 0 00-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 003.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 003.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 00-3.09 3.09z" />
          </svg>
        </div>
        <div>
          <p className="font-semibold text-foreground">Ask VJbrain anything</p>
          <p className="mt-1 text-sm text-muted">
            {hasDocuments
              ? 'Query your ingested plant documents — P&IDs, isometrics, line lists, compliance records.'
              : 'Upload documents first to enable AI-powered querying.'}
          </p>
        </div>
        {hasDocuments && (
          <div className="flex w-full max-w-sm flex-col gap-2">
            {displaySuggestions.map((hint) => (
              <div
                key={hint}
                onClick={() => onSuggestionClick && onSuggestionClick(hint)}
                className="cursor-pointer rounded border border-border bg-panel px-3 py-2 text-left text-sm text-muted transition-colors hover:border-primary/40 hover:text-foreground hover:bg-muted/10"
              >
                {hint}
              </div>
            ))}
          </div>
        )}
      </div>
    )
  }

  return (
    <>
      <div className="flex flex-1 flex-col gap-4 overflow-y-auto px-4 py-4">
        {messages.map((msg) =>
          msg.role === 'user'
            ? <UserMessage key={msg.id} msg={msg} />
            : <AssistantMessage key={msg.id} msg={msg} onOpenSource={handleOpenSource} />
        )}
        {loading && <TypingIndicator />}
        <div ref={bottomRef} />
      </div>

      {viewerDoc && (
        <DocumentViewer
          doc={viewerDoc}
          initialPage={viewerPage}
          onClose={() => setViewerDoc(null)}
        />
      )}
    </>
  )
}
