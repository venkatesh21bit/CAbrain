'use client'

interface ToolbarProps {
  detectionCount: number
  fileName: string | null
  scalePercent: number
  showLabels: boolean
  grayscale: boolean
  onToggleLabels: () => void
  onToggleGrayscale: () => void
  onZoomIn: () => void
  onZoomOut: () => void
  onFit: () => void
}

export function Toolbar({
  detectionCount,
  fileName,
  scalePercent,
  showLabels,
  grayscale,
  onToggleLabels,
  onToggleGrayscale,
  onZoomIn,
  onZoomOut,
  onFit,
}: ToolbarProps) {
  return (
    <div className="flex h-10 flex-shrink-0 items-center justify-between border-b border-border bg-panel px-4">
      <div className="flex items-center gap-2 text-xs text-muted">
        <span className="flex items-center gap-1.5 font-medium text-primary">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M3 3v18h18" />
            <path d="m7 14 4-4 3 3 5-5" />
          </svg>
          {fileName ? fileName.replace(/\.[^.]+$/, '').slice(0, 10) : 'extract'}
        </span>
        <span className="text-muted">{detectionCount} detections</span>
      </div>

      <div className="flex items-center gap-1">
        <ToolToggle label="Labels" active={showLabels} onClick={onToggleLabels} />
        <ToolToggle label="Grayscale" active={grayscale} onClick={onToggleGrayscale} />
        <div className="mx-1 h-5 w-px bg-border" />
        <IconButton label="Zoom out" onClick={onZoomOut}>
          <line x1="5" y1="12" x2="19" y2="12" />
        </IconButton>
        <span className="w-12 text-center text-xs font-medium tabular-nums text-foreground">
          {scalePercent}%
        </span>
        <IconButton label="Zoom in" onClick={onZoomIn}>
          <line x1="12" y1="5" x2="12" y2="19" />
          <line x1="5" y1="12" x2="19" y2="12" />
        </IconButton>
        <IconButton label="Fit to screen" onClick={onFit}>
          <polyline points="15 3 21 3 21 9" />
          <polyline points="9 21 3 21 3 15" />
          <line x1="21" y1="3" x2="14" y2="10" />
          <line x1="3" y1="21" x2="10" y2="14" />
        </IconButton>
      </div>
    </div>
  )
}

function ToolToggle({
  label,
  active,
  onClick,
}: {
  label: string
  active: boolean
  onClick: () => void
}) {
  return (
    <button
      onClick={onClick}
      className={`rounded-md px-2 py-1 text-xs font-medium transition-colors ${
        active ? 'bg-primary/10 text-primary' : 'text-muted hover:bg-background hover:text-foreground'
      }`}
    >
      {label}
    </button>
  )
}

function IconButton({
  label,
  onClick,
  children,
}: {
  label: string
  onClick: () => void
  children: React.ReactNode
}) {
  return (
    <button
      onClick={onClick}
      aria-label={label}
      title={label}
      className="flex h-7 w-7 items-center justify-center rounded-md text-muted transition-colors hover:bg-background hover:text-foreground"
    >
      <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
        {children}
      </svg>
    </button>
  )
}
