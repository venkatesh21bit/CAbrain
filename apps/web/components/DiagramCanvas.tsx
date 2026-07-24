'use client'

import {
  forwardRef,
  useCallback,
  useEffect,
  useImperativeHandle,
  useRef,
  useState,
} from 'react'
import type { Detection } from '../lib/types'
import { GROUP_STYLES } from '../lib/categories'
import { DetailPopup } from './DetailPopup'

interface View {
  scale: number
  x: number
  y: number
}

export interface DiagramCanvasHandle {
  focusDetection: (detection: Detection) => void
  fit: () => void
  zoomIn: () => void
  zoomOut: () => void
}

interface DiagramCanvasProps {
  image: string
  detections: Detection[]
  imgSize: { width: number; height: number }
  selectedId: string | null
  onSelect: (id: string | null) => void
  onImageSize: (size: { width: number; height: number }) => void
  onScaleChange: (percent: number) => void
  showLabels: boolean
  grayscale: boolean
}

const MIN_SCALE = 0.05
const MAX_SCALE = 40

export const DiagramCanvas = forwardRef<DiagramCanvasHandle, DiagramCanvasProps>(
  function DiagramCanvas(
    {
      image,
      detections,
      imgSize,
      selectedId,
      onSelect,
      onImageSize,
      onScaleChange,
      showLabels,
      grayscale,
    },
    ref
  ) {
    const containerRef = useRef<HTMLDivElement>(null)
    const [view, setView] = useState<View>({ scale: 1, x: 0, y: 0 })
    const [animate, setAnimate] = useState(false)
    const [isPanning, setIsPanning] = useState(false)
    const panStart = useRef({ x: 0, y: 0, vx: 0, vy: 0 })

    const clampScale = (s: number) => Math.max(MIN_SCALE, Math.min(s, MAX_SCALE))

    const fitView = useCallback(() => {
      const container = containerRef.current
      if (!container || !imgSize.width || !imgSize.height) return
      const cw = container.clientWidth
      const ch = container.clientHeight
      const scale = Math.min(cw / imgSize.width, ch / imgSize.height) * 0.92
      const x = (cw - imgSize.width * scale) / 2
      const y = (ch - imgSize.height * scale) / 2
      setAnimate(true)
      setView({ scale, x, y })
    }, [imgSize])

    // Fit whenever a new image loads.
    useEffect(() => {
      fitView()
    }, [fitView, image])

    // Report zoom percentage to the toolbar.
    useEffect(() => {
      onScaleChange(Math.round(view.scale * 100))
    }, [view.scale, onScaleChange])

    const zoomAtPoint = useCallback(
      (factor: number, px: number, py: number) => {
        setView((prev) => {
          const newScale = clampScale(prev.scale * factor)
          const ratio = newScale / prev.scale
          return {
            scale: newScale,
            x: px - (px - prev.x) * ratio,
            y: py - (py - prev.y) * ratio,
          }
        })
      },
      []
    )

    // Wheel zoom centered on cursor.
    useEffect(() => {
      const container = containerRef.current
      if (!container) return
      const handleWheel = (e: WheelEvent) => {
        e.preventDefault()
        const rect = container.getBoundingClientRect()
        const px = e.clientX - rect.left
        const py = e.clientY - rect.top
        const factor = e.deltaY < 0 ? 1.12 : 1 / 1.12
        setAnimate(false)
        zoomAtPoint(factor, px, py)
      }
      container.addEventListener('wheel', handleWheel, { passive: false })
      return () => container.removeEventListener('wheel', handleWheel)
    }, [zoomAtPoint])

    // Focus + zoom to a detection so it is centered with correct bounding box.
    const focusDetection = useCallback(
      (detection: Detection) => {
        const container = containerRef.current
        if (!container || !imgSize.width) return
        const cw = container.clientWidth
        const ch = container.clientHeight

        const [nx1, ny1, nx2, ny2] = detection.bbox
        const bx = nx1 * imgSize.width
        const by = ny1 * imgSize.height
        const bw = (nx2 - nx1) * imgSize.width
        const bh = (ny2 - ny1) * imgSize.height

        // Target a comfortable zoom so the component fills ~35% of the viewport.
        const targetScale = clampScale(
          Math.min((cw * 0.35) / bw, (ch * 0.35) / bh)
        )
        const cx = bx + bw / 2
        const cy = by + bh / 2
        const x = cw / 2 - cx * targetScale
        const y = ch / 2 - cy * targetScale

        setAnimate(true)
        setView({ scale: targetScale, x, y })
      },
      [imgSize]
    )

    useImperativeHandle(ref, () => ({
      focusDetection,
      fit: fitView,
      zoomIn: () => {
        const container = containerRef.current
        if (!container) return
        setAnimate(true)
        zoomAtPoint(1.3, container.clientWidth / 2, container.clientHeight / 2)
      },
      zoomOut: () => {
        const container = containerRef.current
        if (!container) return
        setAnimate(true)
        zoomAtPoint(1 / 1.3, container.clientWidth / 2, container.clientHeight / 2)
      },
    }))

    // Panning.
    const onMouseDown = (e: React.MouseEvent) => {
      if (e.button !== 0) return
      setIsPanning(true)
      setAnimate(false)
      panStart.current = { x: e.clientX, y: e.clientY, vx: view.x, vy: view.y }
    }
    const onMouseMove = (e: React.MouseEvent) => {
      if (!isPanning) return
      setView((prev) => ({
        ...prev,
        x: panStart.current.vx + (e.clientX - panStart.current.x),
        y: panStart.current.vy + (e.clientY - panStart.current.y),
      }))
    }
    const endPan = () => setIsPanning(false)

    const selected = detections.find((d) => d.id === selectedId) ?? null

    return (
      <div
        ref={containerRef}
        className={`relative h-full w-full overflow-hidden canvas-grid ${
          isPanning ? 'cursor-grabbing' : 'cursor-grab'
        }`}
        onMouseDown={onMouseDown}
        onMouseMove={onMouseMove}
        onMouseUp={endPan}
        onMouseLeave={endPan}
      >
        <div
          className="absolute left-0 top-0 origin-top-left"
          style={{
            transform: `translate(${view.x}px, ${view.y}px) scale(${view.scale})`,
            transition: animate ? 'transform 0.45s cubic-bezier(0.22, 1, 0.36, 1)' : 'none',
            willChange: 'transform',
          }}
        >
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={image || '/placeholder.svg'}
            alt="P&ID diagram"
            draggable={false}
            onLoad={(e) => {
              const img = e.currentTarget
              onImageSize({ width: img.naturalWidth, height: img.naturalHeight })
            }}
            className="block max-w-none select-none"
            style={{ filter: grayscale ? 'grayscale(1)' : 'none' }}
          />

          {/* Overlay layer sized exactly to the image in natural pixels */}
          {imgSize.width > 0 && (
            <div
              className="absolute left-0 top-0"
              style={{ width: imgSize.width, height: imgSize.height }}
            >
              {detections.map((d) => {
                const [nx1, ny1, nx2, ny2] = d.bbox
                const left = nx1 * imgSize.width
                const top = ny1 * imgSize.height
                const w = (nx2 - nx1) * imgSize.width
                const h = (ny2 - ny1) * imgSize.height
                const style = GROUP_STYLES[d.group] || GROUP_STYLES['Unknown']
                const isSelected = d.id === selectedId

                return (
                  <button
                    key={d.id}
                    onClick={(e) => {
                      e.stopPropagation()
                      onSelect(d.id)
                    }}
                    className="group absolute block"
                    style={{
                      left,
                      top,
                      width: w,
                      height: h,
                      backgroundColor: `rgba(${style.rgb}, ${isSelected ? 0.22 : 0.12})`,
                      border: `${(isSelected ? 2.5 : 1.5) / view.scale}px solid rgba(${style.rgb}, ${isSelected ? 1 : 0.85})`,
                      outline: isSelected
                        ? `${3 / view.scale}px solid rgba(37, 99, 235, 0.9)`
                        : 'none',
                      outlineOffset: `${2 / view.scale}px`,
                      zIndex: isSelected ? 50 : 10,
                    }}
                    aria-label={`${d.tag} — ${d.category}`}
                  />
                )
              })}
            </div>
          )}
        </div>

        {/* Persistent tag chip on the selected box when labels are enabled */}
        {showLabels && selected && imgSize.width > 0 && (
          <SelectedLabel detection={selected} imgSize={imgSize} view={view} />
        )}

        {/* Floating detail popup for the selected component (screen-space) */}
        {selected && (
          <DetailPopup detection={selected} onClose={() => onSelect(null)} />
        )}
      </div>
    )
  }
)

function SelectedLabel({
  detection,
  imgSize,
  view,
}: {
  detection: Detection
  imgSize: { width: number; height: number }
  view: View
}) {
  const [nx1, ny1] = detection.bbox
  const screenX = view.x + nx1 * imgSize.width * view.scale
  const screenY = view.y + ny1 * imgSize.height * view.scale
  return (
    <div
      className="pointer-events-none absolute z-[55] -translate-y-full rounded bg-foreground/90 px-1.5 py-0.5 font-mono text-[11px] font-medium text-background shadow"
      style={{ left: screenX, top: screenY - 4 }}
    >
      {detection.tag}
    </div>
  )
}
