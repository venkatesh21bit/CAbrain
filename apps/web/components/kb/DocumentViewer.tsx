'use client'

import { useEffect, useRef, useState } from 'react'
import type { KBDocument } from '../../lib/types'

interface DocumentViewerProps {
  doc: KBDocument
  initialPage?: number
  onClose: () => void
}

export function DocumentViewer({ doc, initialPage = 1, onClose }: DocumentViewerProps) {
  const iframeRef = useRef<HTMLIFrameElement>(null)
  const [loading, setLoading] = useState(true)
  const serveUrl = `/api/kb/documents/${doc.id}/serve`

  // Close on Escape
  useEffect(() => {
    const handler = (e: KeyboardEvent) => { if (e.key === 'Escape') onClose() }
    window.addEventListener('keydown', handler)
    return () => window.removeEventListener('keydown', handler)
  }, [onClose])

  const isImage = doc.type === 'image'
  const isPdf   = doc.type === 'pdf'

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-background/80 backdrop-blur-sm"
      onClick={(e) => { if (e.target === e.currentTarget) onClose() }}
    >
      <div className="relative flex h-[90vh] w-[90vw] max-w-6xl flex-col rounded-lg border border-border bg-panel shadow-2xl">
        {/* Header */}
        <div className="flex flex-shrink-0 items-center justify-between border-b border-border px-4 py-3">
          <div className="flex min-w-0 items-center gap-3">
            <DocTypeIcon type={doc.type} />
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold text-foreground">{doc.name}</p>
              <p className="text-xs text-muted">
                {doc.page_count > 0 ? `${doc.page_count} pages · ` : ''}
                {doc.chunks} chunks · {(doc.size / 1024).toFixed(1)} KB
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <a
              href={serveUrl}
              download={doc.name}
              className="flex items-center gap-1.5 rounded border border-border px-2.5 py-1.5 text-xs font-medium text-foreground transition-colors hover:bg-canvas"
              title="Download original file"
            >
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
              Download
            </a>
            <button
              onClick={onClose}
              className="flex h-7 w-7 items-center justify-center rounded border border-border text-muted transition-colors hover:bg-canvas hover:text-foreground"
              aria-label="Close viewer"
            >
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
            </button>
          </div>
        </div>

        {/* Content */}
        <div className="relative min-h-0 flex-1 overflow-hidden bg-canvas">
          {loading && (
            <div className="absolute inset-0 flex items-center justify-center">
              <div className="flex items-center gap-2 text-sm text-muted">
                <svg className="animate-spin" width="16" height="16" viewBox="0 0 24 24" fill="none"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/></svg>
                Loading document...
              </div>
            </div>
          )}

          {isPdf && (
            <iframe
              ref={iframeRef}
              src={`${serveUrl}#page=${initialPage}`}
              className="h-full w-full border-0"
              title={doc.name}
              onLoad={() => setLoading(false)}
            />
          )}

          {isImage && (
            // eslint-disable-next-line @next/next/no-img-element
            <img
              src={serveUrl}
              alt={doc.name}
              className="mx-auto h-full w-full object-contain p-4"
              onLoad={() => setLoading(false)}
              onError={() => setLoading(false)}
            />
          )}

          {!isPdf && !isImage && (
            <iframe
              src={serveUrl}
              className="h-full w-full border-0"
              title={doc.name}
              onLoad={() => setLoading(false)}
            />
          )}
        </div>
      </div>
    </div>
  )
}

function DocTypeIcon({ type }: { type: string }) {
  const cls = "h-7 w-7 flex items-center justify-center rounded text-xs font-bold flex-shrink-0"
  if (type === 'pdf')    return <span className={`${cls} bg-valve/15 text-valve`}>PDF</span>
  if (type === 'image')  return <span className={`${cls} bg-instrument/15 text-instrument`}>IMG</span>
  if (type === 'xlsx')   return <span className={`${cls} bg-equipment/15 text-equipment`}>XLS</span>
  if (type === 'docx')   return <span className={`${cls} bg-primary/15 text-primary`}>DOC</span>
  if (type === 'csv')    return <span className={`${cls} bg-opc/15 text-opc`}>CSV</span>
  return                        <span className={`${cls} bg-border text-muted`}>TXT</span>
}
