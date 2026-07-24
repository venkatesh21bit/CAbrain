'use client'

import { useState } from 'react'
import type { KBDocument } from '../../lib/types'
import { DocumentViewer } from './DocumentViewer'
import { PIDInteractiveViewer } from './PIDInteractiveViewer'

interface DocumentLibraryProps {
  documents: KBDocument[]
  onDelete: (id: string) => void
  deleting: string | null
  viewerDoc: KBDocument | null
  setViewerDoc: (doc: KBDocument | null) => void
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

const TYPE_COLORS: Record<string, string> = {
  pdf: 'bg-valve/12 text-valve', docx: 'bg-primary/12 text-primary',
  xlsx: 'bg-equipment/12 text-equipment', csv: 'bg-opc/12 text-opc',
  image: 'bg-instrument/12 text-instrument', text: 'bg-border text-muted',
}
const TYPE_LABELS: Record<string, string> = {
  pdf: 'PDF', docx: 'DOC', xlsx: 'XLS', csv: 'CSV', image: 'IMG', text: 'TXT',
}

function StatusBadge({ status }: { status: KBDocument['status'] }) {
  if (status === 'ready') return (
    <span className="flex items-center gap-1 rounded-full bg-equipment/12 px-2 py-0.5 text-[10px] font-semibold text-equipment">
      <span className="h-1.5 w-1.5 rounded-full bg-equipment" />Ready
    </span>
  )
  if (status === 'processing') return (
    <span className="flex items-center gap-1 rounded-full bg-opc/12 px-2 py-0.5 text-[10px] font-semibold text-opc">
      <svg className="animate-spin" width="9" height="9" viewBox="0 0 24 24" fill="none"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/></svg>
      Processing
    </span>
  )
  return (
    <span className="flex items-center gap-1 rounded-full bg-valve/12 px-2 py-0.5 text-[10px] font-semibold text-valve">
      <span className="h-1.5 w-1.5 rounded-full bg-valve" />Error
    </span>
  )
}

export function DocumentLibrary({ documents, onDelete, deleting, viewerDoc, setViewerDoc }: DocumentLibraryProps) {
  if (documents.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-12 text-center">
        <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-full border border-border">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" className="text-muted"><path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/><polyline points="14 2 14 8 20 8"/></svg>
        </div>
        <p className="text-sm font-medium text-foreground">No documents ingested</p>
        <p className="mt-1 text-xs text-muted">Upload files above to build the knowledge base</p>
      </div>
    )
  }

  return (
    <>
      <div className="space-y-px">
        {documents.map((doc) => (
          <div
            key={doc.id}
            className="group flex items-center gap-3 rounded-md border border-transparent px-3 py-2.5 transition-colors hover:border-border hover:bg-canvas"
          >
            {/* Type badge */}
            <span className={`flex h-7 w-10 flex-shrink-0 items-center justify-center rounded text-[10px] font-bold ${TYPE_COLORS[doc.type] ?? 'bg-border text-muted'}`}>
              {TYPE_LABELS[doc.type] ?? 'DOC'}
            </span>

            {/* Info */}
            <div className="min-w-0 flex-1">
              <button
                onClick={() => doc.status === 'ready' && setViewerDoc(doc)}
                disabled={doc.status !== 'ready'}
                className="block w-full text-left"
                title={doc.status === 'ready' ? `Open ${doc.name}` : undefined}
              >
                <p className={`truncate text-sm font-medium text-foreground ${doc.status === 'ready' ? 'group-hover:text-primary' : ''}`}>
                  {doc.name}
                </p>
                <p className="text-xs text-muted">
                  {formatBytes(doc.size)}
                  {doc.page_count > 0 && ` · ${doc.page_count}p`}
                  {doc.chunks > 0 && ` · ${doc.chunks} chunks`}
                  {' · '}{new Date(doc.ingested_at).toLocaleDateString()}
                </p>
                {doc.error && <p className="mt-0.5 truncate text-xs text-valve">{doc.error}</p>}
              </button>
            </div>

            <StatusBadge status={doc.status} />

            {/* Actions */}
            <div className="flex items-center gap-1 opacity-0 transition-opacity group-hover:opacity-100">
              {doc.status === 'ready' && (
                <button
                  onClick={() => setViewerDoc(doc)}
                  className="flex h-7 w-7 items-center justify-center rounded border border-border text-muted transition-colors hover:border-primary/50 hover:text-primary"
                  title="Open document"
                >
                  <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>
                </button>
              )}
              <button
                onClick={() => onDelete(doc.id)}
                disabled={deleting === doc.id}
                className="flex h-7 w-7 items-center justify-center rounded border border-border text-muted transition-colors hover:border-valve/50 hover:text-valve disabled:opacity-40"
                title="Delete document"
              >
                {deleting === doc.id ? (
                  <svg className="animate-spin" width="12" height="12" viewBox="0 0 24 24" fill="none"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/></svg>
                ) : (
                  <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6M14 11v6"/><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/></svg>
                )}
              </button>
            </div>
          </div>
        ))}
      </div>

      {viewerDoc && (
        viewerDoc.type === 'image' || viewerDoc.type === 'pid' ? (
          <PIDInteractiveViewer doc={viewerDoc} onClose={() => setViewerDoc(null)} />
        ) : (
          <DocumentViewer doc={viewerDoc} onClose={() => setViewerDoc(null)} />
        )
      )}
    </>
  )
}
