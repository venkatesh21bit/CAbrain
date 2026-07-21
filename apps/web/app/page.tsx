'use client'

import { useCallback, useMemo, useRef, useState } from 'react'
import type { Detection, DetectResponse } from '../lib/types'
import { TopBar } from '../components/TopBar'
import { Toolbar } from '../components/Toolbar'
import { GraphSidebar } from '../components/GraphSidebar'
import { DiagramCanvas, type DiagramCanvasHandle } from '../components/DiagramCanvas'

export default function Home() {
  const fileInputRef = useRef<HTMLInputElement>(null)
  const canvasRef = useRef<DiagramCanvasHandle>(null)

  const [image, setImage] = useState<string | null>(null)
  const [fileName, setFileName] = useState<string | null>(null)
  const [detections, setDetections] = useState<Detection[]>([])
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const [imgSize, setImgSize] = useState({ width: 0, height: 0 })
  const [scalePercent, setScalePercent] = useState(100)
  const [showLabels, setShowLabels] = useState(true)
  const [grayscale, setGrayscale] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Read the natural dimensions of a file before uploading so the API can
  // return correctly-scaled (normalized) boxes.
  const readImageSize = (file: File): Promise<{ width: number; height: number }> =>
    new Promise((resolve) => {
      const url = URL.createObjectURL(file)
      const img = new Image()
      img.onload = () => {
        resolve({ width: img.naturalWidth, height: img.naturalHeight })
        URL.revokeObjectURL(url)
      }
      img.onerror = () => {
        resolve({ width: 0, height: 0 })
        URL.revokeObjectURL(url)
      }
      img.src = url
    })

  const runDetection = useCallback(async (file: File) => {
    setError(null)
    setSelectedId(null)
    setDetections([])

    const objUrl = URL.createObjectURL(file)
    setImage(objUrl)
    setFileName(file.name)
    setIsLoading(true)

    try {
      const size = await readImageSize(file)
      const formData = new FormData()
      formData.append('file', file)
      formData.append('width', String(size.width))
      formData.append('height', String(size.height))

      const res = await fetch('/api/detect', { method: 'POST', body: formData })
      const data: DetectResponse = await res.json()

      if (data.status === 'success') {
        setDetections(data.detections)
      } else {
        setError('Detection failed. Please try another image.')
      }
    } catch (err) {
      console.log('[v0] detection request failed:', (err as Error).message)
      setError('Could not reach the detection service.')
    } finally {
      setIsLoading(false)
    }
  }, [])

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file) runDetection(file)
    if (fileInputRef.current) fileInputRef.current.value = ''
  }

  // Selecting from either the sidebar or the canvas focuses the component.
  const handleSelect = useCallback(
    (id: string | null) => {
      setSelectedId(id)
      if (id) {
        const detection = detections.find((d) => d.id === id)
        if (detection) canvasRef.current?.focusDetection(detection)
      }
    },
    [detections]
  )

  const summary = useMemo(() => detections.length, [detections])

  return (
    <div className="flex h-screen flex-col bg-background">
      <TopBar
        fileName={fileName}
        isLoading={isLoading}
        onUploadClick={() => fileInputRef.current?.click()}
        onClose={() => {
          setImage(null)
          setFileName(null)
          setDetections([])
          setSelectedId(null)
        }}
      />

      <Toolbar
        detectionCount={summary}
        fileName={fileName}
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
        <main className="relative min-w-0 flex-1">
          {image ? (
            <DiagramCanvas
              ref={canvasRef}
              image={image}
              detections={detections}
              imgSize={imgSize}
              selectedId={selectedId}
              onSelect={handleSelect}
              onImageSize={setImgSize}
              onScaleChange={setScalePercent}
              showLabels={showLabels}
              grayscale={grayscale}
            />
          ) : (
            <EmptyState onUploadClick={() => fileInputRef.current?.click()} />
          )}

          {error && (
            <div className="absolute bottom-4 left-1/2 -translate-x-1/2 rounded-md border border-red-200 bg-red-50 px-4 py-2 text-sm font-medium text-red-600 shadow">
              {error}
            </div>
          )}
        </main>

        <GraphSidebar
          detections={detections}
          selectedId={selectedId}
          onSelect={handleSelect}
          isLoading={isLoading}
        />
      </div>

      <input
        ref={fileInputRef}
        type="file"
        accept="image/*"
        onChange={handleFileChange}
        className="hidden"
      />
    </div>
  )
}

function EmptyState({ onUploadClick }: { onUploadClick: () => void }) {
  return (
    <div className="canvas-grid flex h-full w-full items-center justify-center">
      <button
        onClick={onUploadClick}
        className="flex flex-col items-center gap-4 rounded-xl border-2 border-dashed border-border bg-panel/70 px-12 py-10 text-center transition-colors hover:border-primary/50 hover:bg-panel"
      >
        <span className="flex h-14 w-14 items-center justify-center rounded-full bg-primary/10 text-primary">
          <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
            <polyline points="17 8 12 3 7 8" />
            <line x1="12" y1="3" x2="12" y2="15" />
          </svg>
        </span>
        <div>
          <p className="text-base font-semibold text-foreground">Upload a P&amp;ID diagram</p>
          <p className="mt-1 text-sm text-muted">
            Detect valves, instruments, and equipment, then verify each component.
          </p>
        </div>
      </button>
    </div>
  )
}
