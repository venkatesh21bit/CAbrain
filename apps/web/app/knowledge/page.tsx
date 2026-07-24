'use client'

import { useCallback, useEffect, useRef, useState } from 'react'
import type { ChatMessage, KBDocument, SourceChunk } from '../../lib/types'
import { UploadZone } from '../../components/kb/UploadZone'
import { DocumentLibrary } from '../../components/kb/DocumentLibrary'
import { ChatPanel } from '../../components/kb/ChatPanel'
import { ChatInput } from '../../components/kb/ChatInput'
import { BackendStatus } from '../../components/kb/BackendStatus'
import { RCAPanel } from '../../components/kb/RCAPanel'

type BackendState = 'checking' | 'ok' | 'unreachable'
type RightTab = 'chat' | 'rca'

export default function KnowledgePage() {
  const [documents, setDocuments] = useState<KBDocument[]>([])
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [uploading, setUploading] = useState(false)
  const [queryLoading, setQueryLoading] = useState(false)
  const [deletingId, setDeletingId] = useState<string | null>(null)
  const [backendStatus, setBackendStatus] = useState<BackendState>('checking')
  const [uploadErrors, setUploadErrors] = useState<string[]>([])
  const [rightTab, setRightTab] = useState<RightTab>('chat')
  const [suggestions, setSuggestions] = useState<string[]>([])
  const [viewerDoc, setViewerDoc] = useState<KBDocument | null>(null)
  const pollRef = useRef<NodeJS.Timeout | null>(null)

  // ── Polling & Status ────────────────────────────────────────────────────────
  const loadDocuments = useCallback(async () => {
    try {
      const res = await fetch('/api/kb/documents')
      const data = await res.json()
      
      setDocuments(prev => {
        const next = data.documents
        // Check if any image document just became ready
        next.forEach((d: KBDocument) => {
          if ((d.type === 'image' || d.type === 'pid') && d.status === 'ready') {
            const old = prev.find(p => p.id === d.id)
            if (old && old.status !== 'ready') {
              setViewerDoc(d) // Auto-open!
            }
          }
        })
        return next
      })
      setBackendStatus('ok')
    } catch (err) {
      setBackendStatus('unreachable')
    }
  }, [])

  // ── Backend health check ────────────────────────────────────────────────────
  const checkBackend = useCallback(async () => {
    try {
      const res = await fetch('/api/kb/health', { cache: 'no-store' })
      const data = await res.json()
      setBackendStatus(data.status === 'ok' ? 'ok' : 'unreachable')
    } catch {
      setBackendStatus('unreachable')
    }
  }, [])

  // ── Load document list ──────────────────────────────────────────────────────
  // (Merged into the top loadDocuments polling)

  // ── Load suggestions ────────────────────────────────────────────────────────
  const loadSuggestions = useCallback(async () => {
    try {
      const res = await fetch('/api/kb/suggestions', { cache: 'no-store' })
      if (!res.ok) return
      const data = await res.json()
      setSuggestions(data.suggestions ?? [])
    } catch {
      // silent fail
    }
  }, [])

  useEffect(() => {
    checkBackend()
    loadDocuments()
    loadSuggestions()
    // Poll for document status updates while any are processing
    pollRef.current = setInterval(() => {
      loadDocuments()
    }, 4000)
    return () => {
      if (pollRef.current) clearInterval(pollRef.current)
    }
  }, [checkBackend, loadDocuments, loadSuggestions])

  // Stop polling when no documents are in processing state
  useEffect(() => {
    const hasProcessing = documents.some((d) => d.status === 'processing')
    if (!hasProcessing && pollRef.current) {
      clearInterval(pollRef.current)
      pollRef.current = null
      // Re-load suggestions when processing finishes
      loadSuggestions()
    }
  }, [documents, loadSuggestions])

  // ── Upload handler ──────────────────────────────────────────────────────────
  const handleFiles = useCallback(
    async (files: File[]) => {
      setUploading(true)
      setUploadErrors([])

      const errors: string[] = []

      await Promise.all(
        files.map(async (file) => {
          try {
            const form = new FormData()
            form.append('file', file)
            const res = await fetch('/api/kb/upload', { method: 'POST', body: form })
            const entry: KBDocument = await res.json()
            if (entry.status === 'error') {
              errors.push(`${file.name}: ${entry.error ?? 'ingestion failed'}`)
            }
            setDocuments((prev) => {
              const idx = prev.findIndex((d) => d.id === entry.id)
              if (idx >= 0) {
                const next = [...prev]
                next[idx] = entry
                return next
              }
              return [entry, ...prev]
            })
          } catch (err) {
            errors.push(`${file.name}: ${(err as Error).message}`)
          }
        }),
      )

      setUploadErrors(errors)
      setUploading(false)

      // Re-start polling for any newly processing docs
      if (!pollRef.current) {
        pollRef.current = setInterval(loadDocuments, 4000)
      }
    },
    [loadDocuments],
  )

  // ── Delete handler ──────────────────────────────────────────────────────────
  const handleDelete = useCallback(async (id: string) => {
    setDeletingId(id)
    try {
      await fetch(`/api/kb/documents/${id}`, { method: 'DELETE' })
      setDocuments((prev) => prev.filter((d) => d.id !== id))
    } finally {
      setDeletingId(null)
    }
  }, [])

  // ── Query handler ───────────────────────────────────────────────────────────
  const handleQuery = useCallback(async (question: string) => {
    const userMsg: ChatMessage = {
      id: crypto.randomUUID(),
      role: 'user',
      content: question,
      timestamp: new Date().toISOString(),
    }
    setMessages((prev) => [...prev, userMsg])
    setQueryLoading(true)

    try {
      const res = await fetch('/api/kb/query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question }),
      })

      const data = await res.json()

      if (!res.ok) {
        throw new Error(data.detail ?? `HTTP ${res.status}`)
      }

      const assistantMsg: ChatMessage = {
        id: crypto.randomUUID(),
        role: 'assistant',
        content: data.answer,
        sources: data.sources as SourceChunk[],
        model: data.model,
        timestamp: new Date().toISOString(),
      }
      setMessages((prev) => [...prev, assistantMsg])
    } catch (err) {
      const errMsg: ChatMessage = {
        id: crypto.randomUUID(),
        role: 'assistant',
        content: `Error: ${(err as Error).message}`,
        timestamp: new Date().toISOString(),
      }
      setMessages((prev) => [...prev, errMsg])
    } finally {
      setQueryLoading(false)
    }
  }, [])

  const readyDocs = documents.filter((d) => d.status === 'ready')

  return (
    <div className="flex h-screen flex-col bg-background">
      {/* ── Top bar ─────────────────────────────────────────────────────────── */}
      <header className="flex h-12 flex-shrink-0 items-center justify-between border-b border-border bg-panel px-4">
        <div className="flex items-center gap-3">
          {/* Back to P&ID */}
          <a
            href="/"
            className="flex items-center gap-1.5 text-xs text-muted hover:text-foreground transition-colors"
          >
            <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10.5 19.5L3 12m0 0l7.5-7.5M3 12h18" />
            </svg>
            P&amp;ID Viewer
          </a>
          <span className="text-border">|</span>
          <div className="flex items-center gap-2">
            <svg className="h-4 w-4 text-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5}
                d="M9.813 15.904L9 18.75l-.813-2.846a4.5 4.5 0 00-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 003.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 003.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 00-3.09 3.09z" />
            </svg>
            <span className="text-sm font-semibold text-foreground">Knowledge Base</span>
          </div>
          <span className="rounded bg-primary/10 px-2 py-0.5 font-mono text-xs font-semibold text-primary">
            {readyDocs.length} doc{readyDocs.length !== 1 ? 's' : ''}
          </span>
        </div>

        <BackendStatus status={backendStatus} />
      </header>

      {/* ── Main layout: left panel (library) + right panel (chat) ──────────── */}
      <div className="flex flex-1 overflow-hidden">

        {/* Left: Upload + Document Library */}
        <aside className="flex w-[380px] flex-shrink-0 flex-col border-r border-border bg-panel">
          {/* Upload zone */}
          <div className="border-b border-border p-4">
            <UploadZone onFiles={handleFiles} uploading={uploading} />

            {/* Upload errors */}
            {uploadErrors.length > 0 && (
              <div className="mt-3 rounded border border-valve/30 bg-valve/5 px-3 py-2">
                {uploadErrors.map((e, i) => (
                  <p key={i} className="text-xs text-valve">{e}</p>
                ))}
              </div>
            )}
          </div>

          {/* Library header */}
          <div className="flex items-center justify-between border-b border-border px-4 py-2.5">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-muted">
              Document Library
            </h2>
            <div className="flex items-center gap-2">
              {documents.some((d) => d.status === 'processing') && (
                <span className="text-xs text-opc animate-pulse">Indexing…</span>
              )}
              <span className="font-mono text-xs text-muted">{documents.length}</span>
            </div>
          </div>

          {/* Document list */}
          <div className="flex-1 overflow-y-auto scroll-thin">
            <DocumentLibrary
              documents={documents}
              onDelete={handleDelete}
              deleting={deletingId}
              viewerDoc={viewerDoc}
              setViewerDoc={setViewerDoc}
            />
          </div>
        </aside>

        {/* Right: Chat / RCA */}
        <main className="flex flex-1 flex-col overflow-hidden">
          {/* Tab bar */}
          <div className="flex items-center border-b border-border bg-panel">
            {(['chat', 'rca'] as RightTab[]).map((tab) => (
              <button
                key={tab}
                onClick={() => setRightTab(tab)}
                className={`relative flex items-center gap-1.5 px-4 py-2.5 text-xs font-semibold transition-colors ${
                  rightTab === tab
                    ? 'text-foreground after:absolute after:bottom-0 after:left-0 after:right-0 after:h-0.5 after:bg-primary'
                    : 'text-muted hover:text-foreground'
                }`}
              >
                {tab === 'chat' ? (
                  <>
                    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
                    AI Query
                    {messages.length > 0 && (
                      <span className="rounded-full bg-primary/15 px-1.5 py-0.5 font-mono text-[9px] font-bold text-primary">
                        {messages.length}
                      </span>
                    )}
                  </>
                ) : (
                  <>
                    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="3"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/><path d="M4.93 4.93a10 10 0 0 0 0 14.14"/><path d="M16.24 7.76a6 6 0 0 1 0 8.49"/><path d="M7.76 7.76a6 6 0 0 0 0 8.49"/></svg>
                    RCA &amp; Maintenance
                  </>
                )}
              </button>
            ))}

            {/* Chat clear button */}
            {rightTab === 'chat' && messages.length > 0 && (
              <button
                onClick={() => setMessages([])}
                className="ml-auto px-4 text-xs text-muted hover:text-foreground"
              >
                Clear
              </button>
            )}
          </div>

          {/* Chat panel */}
          {rightTab === 'chat' && (
            <>
              <ChatPanel
                messages={messages}
                loading={queryLoading}
                hasDocuments={readyDocs.length > 0}
                documents={documents}
                suggestions={suggestions}
                onSuggestionClick={handleQuery}
              />
              <ChatInput
                onSubmit={handleQuery}
                loading={queryLoading}
                disabled={readyDocs.length === 0}
              />
            </>
          )}

          {/* RCA / Maintenance panel */}
          {rightTab === 'rca' && (
            <div className="flex flex-1 overflow-hidden">
              <RCAPanel documents={documents} />
            </div>
          )}
        </main>
      </div>
    </div>
  )
}
