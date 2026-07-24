'use client'

import { useMemo, useState } from 'react'
import type { ComponentGroup, Detection } from '../lib/types'
import { GROUP_ORDER, GROUP_STYLES, confidenceColor, confidenceDot } from '../lib/categories'

interface GraphSidebarProps {
  detections: Detection[]
  selectedId: string | null
  onSelect: (id: string) => void
  isLoading: boolean
  onUpdateDetection?: (id: string, newTag: string) => void
}

type FilterTab = 'all' | ComponentGroup

export function GraphSidebar({ detections, selectedId, onSelect, isLoading, onUpdateDetection }: GraphSidebarProps) {
  const [tab, setTab] = useState<FilterTab>('all')
  const [query, setQuery] = useState('')

  const counts = useMemo(() => {
    const c: Record<ComponentGroup, number> = { Equipment: 0, Valve: 0, Instrument: 0, Opc: 0 }
    detections.forEach((d) => {
      c[d.group]++
    })
    return c
  }, [detections])

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    return detections.filter((d) => {
      const matchTab = tab === 'all' || d.group === tab
      const matchQuery =
        !q ||
        d.tag.toLowerCase().includes(q) ||
        d.category.toLowerCase().includes(q)
      return matchTab && matchQuery
    })
  }, [detections, tab, query])

  const grouped = useMemo(() => {
    const g: Record<string, Detection[]> = {}
    filtered.forEach((d) => {
      ;(g[d.group] ??= []).push(d)
    })
    return g
  }, [filtered])

  return (
    <aside className="flex w-[340px] flex-shrink-0 flex-col bg-panel">
      {/* Tabs row */}
      <div className="flex items-center gap-4 border-b border-border px-4">
        {['Graph', 'DEXPI', 'Verify', 'Pipes'].map((t, i) => (
          <button
            key={t}
            className={`border-b-2 py-3 text-sm font-medium transition-colors ${
              i === 0
                ? 'border-primary text-foreground'
                : 'border-transparent text-muted hover:text-foreground'
            }`}
          >
            {t}
          </button>
        ))}
      </div>

      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3">
        <div className="flex items-center gap-2">
          <h2 className="text-sm font-semibold text-foreground">Extracted graph</h2>
          <span className="text-sm font-medium text-muted">{detections.length}</span>
        </div>
        <span className="flex items-center gap-1.5 text-xs font-medium text-primary">
          <span className="relative flex h-2 w-2">
            <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-primary opacity-60" />
            <span className="relative inline-flex h-2 w-2 rounded-full bg-primary" />
          </span>
          {isLoading ? 'running' : 'ready'}
        </span>
      </div>

      {/* Filter pills */}
      <div className="flex flex-wrap gap-1.5 px-4 pb-3">
        <FilterPill active={tab === 'all'} onClick={() => setTab('all')} label="All" count={detections.length} />
        {GROUP_ORDER.map((g) => (
          <FilterPill
            key={g}
            active={tab === g}
            onClick={() => setTab(g)}
            label={g}
            count={counts[g]}
          />
        ))}
      </div>

      {/* Search */}
      <div className="px-4 pb-3">
        <div className="relative">
          <svg
            className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 text-muted"
            width="15"
            height="15"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
          >
            <circle cx="11" cy="11" r="8" />
            <line x1="21" y1="21" x2="16.65" y2="16.65" />
          </svg>
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search tags & classes..."
            className="w-full rounded-md border border-border bg-background py-1.5 pl-8 pr-3 text-sm text-foreground placeholder:text-muted focus:border-primary focus:outline-none focus:ring-1 focus:ring-primary"
          />
        </div>
      </div>

      {/* List */}
      <div className="scroll-thin flex-1 overflow-y-auto px-2 pb-4">
        {filtered.length === 0 ? (
          <p className="px-2 py-8 text-center text-sm text-muted">
            {detections.length === 0 ? 'Upload a diagram to extract components.' : 'No matching components.'}
          </p>
        ) : (
          GROUP_ORDER.filter((g) => grouped[g]?.length).map((g) => (
            <div key={g} className="mb-2">
              <div className="flex items-center gap-2 px-2 pb-1 pt-3">
                <span className={`text-xs font-semibold uppercase tracking-wide ${GROUP_STYLES[g].label}`}>
                  {g}
                </span>
                <span className="text-xs text-muted">{grouped[g].length}</span>
              </div>
              {grouped[g].map((d) => {
                const isSelected = d.id === selectedId
                const needsReview = d.confidence < 0.6 && !d.verified
                return (
                  <DetectionListItem 
                    key={d.id} 
                    detection={d} 
                    isSelected={isSelected} 
                    needsReview={needsReview} 
                    onSelect={() => onSelect(d.id)} 
                    onUpdate={(newTag) => onUpdateDetection?.(d.id, newTag)}
                  />
                )
              })}
            </div>
          ))
        )}
      </div>
    </aside>
  )
}

function DetectionListItem({ 
  detection: d, 
  isSelected, 
  needsReview, 
  onSelect, 
  onUpdate 
}: { 
  detection: Detection, 
  isSelected: boolean, 
  needsReview: boolean, 
  onSelect: () => void,
  onUpdate: (tag: string) => void
}) {
  const [editing, setEditing] = useState(false)
  const [val, setVal] = useState(d.tag)

  const handleSave = (e?: React.FormEvent) => {
    if (e) e.preventDefault()
    if (val.trim() !== '') {
      onUpdate(val.trim())
    }
    setEditing(false)
  }

  return (
    <div className={`group flex flex-col w-full rounded-md px-2 py-2 text-left transition-colors ${
      isSelected ? 'bg-primary/10 ring-1 ring-primary/30' : 'hover:bg-background'
    } ${needsReview ? 'border-l-2 border-valve/80 bg-valve/5' : ''}`}>
      <button
        onClick={onSelect}
        className="flex items-center justify-between w-full"
      >
        <div className="min-w-0 flex-1 text-left">
          <div className="truncate font-mono text-sm font-medium text-foreground">
            {d.tag}
          </div>
          <div className="truncate text-xs text-muted">{d.category}</div>
        </div>
        <div className="flex flex-shrink-0 items-center gap-2 pl-2">
          <span className={`text-xs font-medium ${confidenceColor(d.confidence)}`}>
            {Math.round(d.confidence * 100)}%
          </span>
          <span className={`h-1.5 w-1.5 rounded-full ${confidenceDot(d.confidence)}`} />
        </div>
      </button>

      {/* Review prompt */}
      {needsReview && !editing && (
        <div className="mt-2 flex items-center justify-between rounded bg-valve/10 px-2 py-1.5">
          <span className="text-[10px] font-semibold text-valve">REVIEW REQUIRED</span>
          <button 
            onClick={(e) => { e.stopPropagation(); setEditing(true) }}
            className="text-[10px] font-bold text-valve hover:underline"
          >
            EDIT TAG
          </button>
        </div>
      )}

      {/* Edit input */}
      {editing && (
        <form onSubmit={handleSave} className="mt-2 flex items-center gap-2">
          <input 
            type="text" 
            value={val} 
            onChange={e => setVal(e.target.value)} 
            className="w-full flex-1 rounded border border-border bg-background px-2 py-1 text-xs text-foreground focus:border-primary focus:outline-none"
            autoFocus
          />
          <button type="submit" className="rounded bg-primary px-2 py-1 text-xs font-semibold text-primary-foreground">Save</button>
        </form>
      )}
    </div>
  )
}

function FilterPill({
  active,
  onClick,
  label,
  count,
}: {
  active: boolean
  onClick: () => void
  label: string
  count: number
}) {
  return (
    <button
      onClick={onClick}
      className={`flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium transition-colors ${
        active
          ? 'bg-primary text-primary-foreground'
          : 'bg-background text-muted hover:text-foreground'
      }`}
    >
      {label}
      <span className={active ? 'text-primary-foreground/80' : 'text-muted'}>{count}</span>
    </button>
  )
}
