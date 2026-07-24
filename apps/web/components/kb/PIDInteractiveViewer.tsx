'use client'

import { useEffect, useRef, useState, useCallback } from 'react'
import type { KBDocument, Detection } from '../../lib/types'
import { Toolbar } from '../Toolbar'
import { GraphSidebar } from '../GraphSidebar'
import { DiagramCanvas, type DiagramCanvasHandle } from '../DiagramCanvas'
import { ChatPanel } from './ChatPanel'
import { ChatInput } from './ChatInput'

interface PIDInteractiveViewerProps {
  doc: KBDocument
  onClose: () => void
}

export function PIDInteractiveViewer({ doc, onClose }: PIDInteractiveViewerProps) {
  const canvasRef = useRef<DiagramCanvasHandle>(null)
  const serveUrl = `/api/kb/documents/${doc.id}/serve`

  const [detections, setDetections] = useState<Detection[]>([])
  const [loading, setLoading] = useState(true)
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [imgSize, setImgSize] = useState({ width: 0, height: 0 })
  const [scalePercent, setScalePercent] = useState(100)
  const [showLabels, setShowLabels] = useState(true)
  const [grayscale, setGrayscale] = useState(false)
  
  // Right sidebar state: 'components' | 'chat'
  const [sidebarTab, setSidebarTab] = useState<'components' | 'chat'>('components')

  // Close on Escape
  useEffect(() => {
    const handler = (e: KeyboardEvent) => { if (e.key === 'Escape') onClose() }
    window.addEventListener('keydown', handler)
    return () => window.removeEventListener('keydown', handler)
  }, [onClose])

  // Fetch detections on mount
  useEffect(() => {
    async function fetchDetections() {
      try {
        const res = await fetch(`/api/kb/documents/${doc.id}/detections`)
        if (res.ok) {
          const data = await res.json()
          setDetections(data.detections || [])
        }
      } catch (err) {
        console.error("Failed to fetch detections:", err)
      } finally {
        setLoading(false)
      }
    }
    fetchDetections()
  }, [doc.id])

  const handleSelect = useCallback((id: string | null) => {
    setSelectedId(id)
    if (id) {
      const detection = detections.find((d) => d.id === id)
      if (detection) canvasRef.current?.focusDetection(detection)
    }
  }, [detections])

  // Update a detection tag (human-in-the-loop)
  const handleUpdateDetection = useCallback((id: string, newTag: string) => {
    setDetections(prev => prev.map(d => {
      if (d.id === id) {
        return { ...d, tag: newTag, verified: true }
      }
      return d
    }))
  }, [])

  return (
    <div className="fixed inset-0 z-50 flex flex-col bg-background">
      {/* Header */}
      <div className="flex h-12 flex-shrink-0 items-center justify-between border-b border-border bg-panel px-4">
        <div className="flex items-center gap-3">
          <button onClick={onClose} className="flex items-center gap-1.5 text-xs text-muted hover:text-foreground">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M19 12H5M12 19l-7-7 7-7"/></svg>
            Back to Library
          </button>
          <span className="text-border">|</span>
          <p className="text-sm font-semibold text-foreground">{doc.name}</p>
        </div>
      </div>

      <Toolbar
        detectionCount={detections.length}
        fileName={doc.name}
        scalePercent={scalePercent}
        showLabels={showLabels}
        grayscale={grayscale}
        onToggleLabels={() => setShowLabels((v) => !v)}
        onToggleGrayscale={() => setGrayscale((v) => !v)}
        onZoomIn={() => canvasRef.current?.zoomIn()}
        onZoomOut={() => canvasRef.current?.zoomOut()}
        onFit={() => canvasRef.current?.fit()}
      />

      <div className="flex min-h-0 flex-1">
        <main className="relative min-w-0 flex-1 bg-canvas">
          <DiagramCanvas
            ref={canvasRef}
            image={serveUrl}
            detections={detections}
            imgSize={imgSize}
            selectedId={selectedId}
            onSelect={handleSelect}
            onImageSize={setImgSize}
            onScaleChange={setScalePercent}
            showLabels={showLabels}
            grayscale={grayscale}
          />
        </main>

        {/* Sidebar */}
        <aside className="flex w-[380px] flex-shrink-0 flex-col border-l border-border bg-panel">
          <div className="flex items-center border-b border-border">
            <button
              onClick={() => setSidebarTab('components')}
              className={`flex-1 px-4 py-2.5 text-xs font-semibold transition-colors ${
                sidebarTab === 'components' ? 'bg-background text-foreground' : 'text-muted hover:text-foreground'
              }`}
            >
              Components ({detections.length})
            </button>
            <button
              onClick={() => setSidebarTab('chat')}
              className={`flex-1 px-4 py-2.5 text-xs font-semibold transition-colors ${
                sidebarTab === 'chat' ? 'bg-background text-foreground' : 'text-muted hover:text-foreground'
              }`}
            >
              VJ Brain Chat
            </button>
          </div>
          
          <div className="flex-1 overflow-hidden relative">
            {sidebarTab === 'components' ? (
              <div className="absolute inset-0 overflow-y-auto">
                <GraphSidebar
                  detections={detections}
                  selectedId={selectedId}
                  onSelect={handleSelect}
                  isLoading={loading}
                  onUpdateDetection={handleUpdateDetection}
                />
              </div>
            ) : (
              <div className="absolute inset-0 flex flex-col bg-background">
                <ChatPanel 
                  messages={[]} 
                  loading={false} 
                  hasDocuments={true}
                  documents={[doc]}
                />
                <ChatInput onSubmit={() => {}} loading={false} disabled={false} />
              </div>
            )}
          </div>
        </aside>
      </div>
    </div>
  )
}
