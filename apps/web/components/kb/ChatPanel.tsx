'use client'

import { useEffect, useRef } from 'react'
import type { ChatMessage, SourceChunk } from '../../lib/types'

interface ChatPanelProps {
  messages: ChatMessage[]
  loading: boolean
  hasDocuments: boolean
}

function SourceCard({ chunk }: { chunk: SourceChunk }) {
  return (
    <div className="rounded border border-border bg-canvas/70 px-3 py-2 text-xs">
      <div className="flex items-center justify-between gap-2 mb-1">
        <span className="font-mono font-semibold text-primary truncate">{chunk.source}</span>
        <span className="flex-shrink-0 text-muted">p.{chunk.page}</span>
      </div>
      <p className="text-muted leading-relaxed line-clamp-3">{chunk.content}</p>
    </div>
  )
}

function AssistantMessage({ msg }: { msg: ChatMessage }) {
  return (
    <div className="flex flex-col gap-2">
      {/* Answer bubble */}
      <div className="rounded-lg border border-border bg-panel px-4 py-3">
        <div className="flex items-center gap-2 mb-2">
          <div className="flex h-5 w-5 items-center justify-center rounded-full bg-primary">
            <svg className="h-3 w-3 text-white" fill="currentColor" viewBox="0 0 20 20">
              <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.857-9.809a.75.75 0 00-1.214-.882l-3.483 4.79-1.88-1.88a.75.75 0 10-1.06 1.061l2.5 2.5a.75.75 0 001.137-.089l4-5.5z" clipRule="evenodd" />
            </svg>
          </div>
          <span className="text-xs font-semibold text-primary">VJbrain</span>
          {msg.model && (
            <span className="ml-auto font-mono text-[10px] text-muted">{msg.model}</span>
          )}
        </div>
        <p className="text-sm text-foreground leading-relaxed whitespace-pre-wrap">{msg.content}</p>
      </div>

      {/* Source citations */}
      {msg.sources && msg.sources.length > 0 && (
        <div className="pl-2">
          <p className="mb-1.5 text-xs font-semibold text-muted uppercase tracking-wide">
            Sources ({msg.sources.length})
          </p>
          <div className="flex flex-col gap-1.5">
            {msg.sources.map((s, i) => (
              <SourceCard key={i} chunk={s} />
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

export function ChatPanel({ messages, loading, hasDocuments }: ChatPanelProps) {
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  if (messages.length === 0 && !loading) {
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
          <div className="flex flex-col gap-2 w-full max-w-sm">
            {[
              'List all gate valves in line 20-PL-2001',
              'What is the design pressure for vessel 20-VA50?',
              'Show compliance status for instrument ZS-2002',
            ].map((hint) => (
              <div
                key={hint}
                className="rounded border border-border bg-panel px-3 py-2 text-left text-sm text-muted
                           hover:border-primary/40 hover:text-foreground transition-colors cursor-default"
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
    <div className="flex flex-1 flex-col gap-4 overflow-y-auto px-4 py-4 scroll-thin">
      {messages.map((msg) =>
        msg.role === 'user'
          ? <UserMessage key={msg.id} msg={msg} />
          : <AssistantMessage key={msg.id} msg={msg} />
      )}
      {loading && <TypingIndicator />}
      <div ref={bottomRef} />
    </div>
  )
}
