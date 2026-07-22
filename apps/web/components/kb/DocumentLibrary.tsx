'use client'

import type { KBDocument } from '../../lib/types'

interface DocumentLibraryProps {
  documents: KBDocument[]
  onDelete: (id: string) => void
  deleting: string | null
}

const TYPE_ICON: Record<string, string> = {
  pdf: 'PDF',
  docx: 'DOC',
  xlsx: 'XLS',
  csv: 'CSV',
  image: 'IMG',
  text: 'TXT',
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

function StatusBadge({ status }: { status: KBDocument['status'] }) {
  const map = {
    ready: 'bg-equipment/15 text-equipment',
    processing: 'bg-opc/15 text-opc',
    error: 'bg-valve/15 text-valve',
  }
  return (
    <span className={`inline-flex items-center gap-1 rounded px-2 py-0.5 text-xs font-medium ${map[status]}`}>
      {status === 'processing' && (
        <svg className="h-3 w-3 animate-spin" fill="none" viewBox="0 0 24 24">
          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
          <path className="opacity-75" fill="currentColor"
            d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
        </svg>
      )}
      {status}
    </span>
  )
}

export function DocumentLibrary({ documents, onDelete, deleting }: DocumentLibraryProps) {
  if (documents.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-12 text-center">
        <svg className="mb-3 h-10 w-10 text-border" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.2}
            d="M19.5 14.25v-2.625a3.375 3.375 0 00-3.375-3.375h-1.5A1.125 1.125 0 0113.5 7.125v-1.5a3.375 3.375 0 00-3.375-3.375H8.25m0 12.75h7.5m-7.5 3H12M10.5 2.25H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 00-9-9z" />
        </svg>
        <p className="text-sm font-medium text-muted">No documents ingested yet</p>
        <p className="mt-1 text-xs text-muted/70">Upload files above to build the knowledge base</p>
      </div>
    )
  }

  return (
    <div className="divide-y divide-border">
      {documents.map((doc) => (
        <div key={doc.id} className="flex items-start gap-3 px-4 py-3 hover:bg-canvas/50 transition-colors">
          {/* Type badge */}
          <div className="mt-0.5 flex h-8 w-8 flex-shrink-0 items-center justify-center
                          rounded bg-primary/10 font-mono text-[10px] font-bold text-primary">
            {TYPE_ICON[doc.type] ?? 'DOC'}
          </div>

          {/* Main info */}
          <div className="min-w-0 flex-1">
            <div className="flex items-center gap-2">
              <span className="truncate text-sm font-medium text-foreground">{doc.name}</span>
              <StatusBadge status={doc.status} />
            </div>
            <div className="mt-0.5 flex flex-wrap items-center gap-x-3 gap-y-0.5">
              <span className="text-xs text-muted">{formatBytes(doc.size)}</span>
              {doc.page_count > 0 && (
                <span className="text-xs text-muted">{doc.page_count} pages</span>
              )}
              {doc.chunks > 0 && (
                <span className="text-xs text-muted">{doc.chunks} chunks</span>
              )}
              <span className="text-xs text-muted">
                {new Date(doc.ingested_at).toLocaleString()}
              </span>
            </div>
            {doc.error && (
              <p className="mt-1 text-xs text-valve truncate">{doc.error}</p>
            )}
          </div>

          {/* Delete button */}
          <button
            onClick={() => onDelete(doc.id)}
            disabled={deleting === doc.id}
            aria-label={`Remove ${doc.name}`}
            className="flex-shrink-0 rounded p-1 text-muted hover:bg-valve/10 hover:text-valve
                       disabled:opacity-40 transition-colors"
          >
            {deleting === doc.id ? (
              <svg className="h-4 w-4 animate-spin" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
              </svg>
            ) : (
              <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5}
                  d="M14.74 9l-.346 9m-4.788 0L9.26 9m9.968-3.21c.342.052.682.107 1.022.166m-1.022-.165L18.16 19.673a2.25 2.25 0 01-2.244 2.077H8.084a2.25 2.25 0 01-2.244-2.077L4.772 5.79m14.456 0a48.108 48.108 0 00-3.478-.397m-12 .562c.34-.059.68-.114 1.022-.165m0 0a48.11 48.11 0 013.478-.397m7.5 0v-.916c0-1.18-.91-2.164-2.09-2.201a51.964 51.964 0 00-3.32 0c-1.18.037-2.09 1.022-2.09 2.201v.916m7.5 0a48.667 48.667 0 00-7.5 0" />
              </svg>
            )}
          </button>
        </div>
      ))}
    </div>
  )
}
