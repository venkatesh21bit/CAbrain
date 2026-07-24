'use client'

import type { Detection } from '../lib/types'
import { GROUP_STYLES } from '../lib/categories'

interface DetailPopupProps {
  detection: Detection
  onClose: () => void
}

export function DetailPopup({ detection, onClose }: DetailPopupProps) {
  const style = GROUP_STYLES[detection.group] || GROUP_STYLES['Unknown']

  return (
    <div className="pointer-events-auto absolute right-4 top-4 z-[60] w-64 rounded-lg border border-border bg-panel/95 shadow-xl backdrop-blur">
      <div className="flex items-start justify-between gap-2 border-b border-border px-3 py-2.5">
        <div className="flex items-center gap-2">
          <span
            className="mt-1 inline-block h-2 w-2 flex-shrink-0 rounded-full"
            style={{ backgroundColor: `rgb(${style.rgb})` }}
          />
          <div>
            <div className="flex items-center gap-2">
              <span className="font-mono text-sm font-semibold text-foreground">
                {detection.tag}
              </span>
              <span className="text-xs font-medium text-muted">
                {Math.round(detection.confidence * 100)}%
              </span>
            </div>
            <div className="text-xs text-muted">
              {detection.category}
              {detection.verified && (
                <span className="ml-1.5 inline-flex items-center gap-1 text-emerald-600">
                  <span aria-hidden>·</span> Verified
                </span>
              )}
            </div>
          </div>
        </div>
        <button
          onClick={onClose}
          className="rounded p-0.5 text-muted transition-colors hover:bg-border/60 hover:text-foreground"
          aria-label="Close details"
        >
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <line x1="18" y1="6" x2="6" y2="18" />
            <line x1="6" y1="6" x2="18" y2="18" />
          </svg>
        </button>
      </div>

      <dl className="px-3 py-2.5">
        {Object.entries(detection.properties).map(([key, value]) => (
          <div key={key} className="flex items-center justify-between py-1 text-xs">
            <dt className="text-muted">{key}</dt>
            <dd className="font-mono font-medium text-foreground">{value}</dd>
          </div>
        ))}
      </dl>
    </div>
  )
}
