'use client'

interface BackendStatusProps {
  status: 'checking' | 'ok' | 'unreachable'
}

export function BackendStatus({ status }: BackendStatusProps) {
  if (status === 'checking') {
    return (
      <div className="flex items-center gap-1.5 text-xs text-muted">
        <span className="h-1.5 w-1.5 rounded-full bg-opc animate-pulse" />
        Connecting to RAG backend…
      </div>
    )
  }

  if (status === 'unreachable') {
    return (
      <div className="flex items-center gap-1.5 text-xs text-valve">
        <span className="h-1.5 w-1.5 rounded-full bg-valve" />
        RAG backend offline — start the Python API server
      </div>
    )
  }

  return (
    <div className="flex items-center gap-1.5 text-xs text-equipment">
      <span className="h-1.5 w-1.5 rounded-full bg-equipment" />
      RAG backend connected
    </div>
  )
}
