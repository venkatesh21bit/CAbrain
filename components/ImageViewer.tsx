'use client'

import { useRef, useEffect, useState } from 'react'
import BoundingBox from './BoundingBox'

interface Detection {
  id: string
  bbox: [number, number, number, number]
  tag: string
  category: string
  group: string
  confidence: number
}

interface ImageViewerProps {
  imageSrc: string
  detections: Detection[]
  selectedDetectionId: string | null
  onSelectDetection: (id: string) => void
}

export default function ImageViewer({
  imageSrc,
  detections,
  selectedDetectionId,
  onSelectDetection,
}: ImageViewerProps) {
  const containerRef = useRef<HTMLDivElement>(null)
  const canvasRef = useRef<HTMLDivElement>(null)
  const imgRef = useRef<HTMLImageElement>(null)

  const [scale, setScale] = useState(1)
  const [translate, setTranslate] = useState({ x: 0, y: 0 })
  const [isDragging, setIsDragging] = useState(false)
  const [dragStart, setDragStart] = useState({ x: 0, y: 0 })
  const [imgDimensions, setImgDimensions] = useState({ width: 0, height: 0 })

  // Handle image load to fit to container
  const handleImageLoad = (e: React.SyntheticEvent<HTMLImageElement>) => {
    const img = e.currentTarget
    const naturalWidth = img.naturalWidth
    const naturalHeight = img.naturalHeight

    setImgDimensions({ width: naturalWidth, height: naturalHeight })

    // Calculate initial scale to fit image in container
    if (containerRef.current) {
      const containerWidth = containerRef.current.clientWidth
      const containerHeight = containerRef.current.clientHeight

      const scaleX = containerWidth / naturalWidth
      const scaleY = containerHeight / naturalHeight
      const initialScale = Math.min(scaleX, scaleY) * 0.95 // 95% to add padding

      setScale(initialScale)

      // Center the image
      const scaledWidth = naturalWidth * initialScale
      const scaledHeight = naturalHeight * initialScale
      const centerX = (containerWidth - scaledWidth) / 2
      const centerY = (containerHeight - scaledHeight) / 2

      setTranslate({ x: centerX, y: centerY })
    }
  }

  // Mouse wheel zoom
  useEffect(() => {
    const container = containerRef.current
    if (!container) return

    const handleWheel = (e: WheelEvent) => {
      e.preventDefault()

      const zoomSensitivity = 0.15
      const delta = e.deltaY > 0 ? -1 : 1
      const newScale = Math.max(0.1, Math.min(scale + delta * zoomSensitivity * scale, 20))

      // Get mouse position relative to container
      const rect = container.getBoundingClientRect()
      const mouseX = e.clientX - rect.left
      const mouseY = e.clientY - rect.top

      // Calculate the point to zoom into
      const pointX = (mouseX - translate.x) / scale
      const pointY = (mouseY - translate.y) / scale

      // Calculate new translate to keep the zoom point fixed
      const newTranslate = {
        x: mouseX - pointX * newScale,
        y: mouseY - pointY * newScale,
      }

      setScale(newScale)
      setTranslate(newTranslate)
    }

    container.addEventListener('wheel', handleWheel, { passive: false })
    return () => container.removeEventListener('wheel', handleWheel)
  }, [scale, translate])

  // Panning
  const handleMouseDown = (e: React.MouseEvent) => {
    if (e.button !== 0) return // Only left click
    setIsDragging(true)
    setDragStart({ x: e.clientX - translate.x, y: e.clientY - translate.y })
  }

  const handleMouseMove = (e: React.MouseEvent) => {
    if (!isDragging) return
    setTranslate({
      x: e.clientX - dragStart.x,
      y: e.clientY - dragStart.y,
    })
  }

  const handleMouseUp = () => {
    setIsDragging(false)
  }

  // Controls
  const handleZoomIn = () => {
    setScale((prev) => Math.min(prev * 1.3, 20))
  }

  const handleZoomOut = () => {
    setScale((prev) => Math.max(prev / 1.3, 0.1))
  }

  const handleReset = () => {
    if (containerRef.current && imgDimensions.width > 0) {
      const containerWidth = containerRef.current.clientWidth
      const containerHeight = containerRef.current.clientHeight

      const scaleX = containerWidth / imgDimensions.width
      const scaleY = containerHeight / imgDimensions.height
      const initialScale = Math.min(scaleX, scaleY) * 0.95

      setScale(initialScale)

      const scaledWidth = imgDimensions.width * initialScale
      const scaledHeight = imgDimensions.height * initialScale
      const centerX = (containerWidth - scaledWidth) / 2
      const centerY = (containerHeight - scaledHeight) / 2

      setTranslate({ x: centerX, y: centerY })
    }
  }

  const handleFitToWindow = () => {
    handleReset()
  }

  return (
    <div
      ref={containerRef}
      className="w-full h-full overflow-hidden bg-gradient-to-br from-gray-100 to-gray-200 relative cursor-grab active:cursor-grabbing"
      onMouseDown={handleMouseDown}
      onMouseMove={handleMouseMove}
      onMouseUp={handleMouseUp}
      onMouseLeave={handleMouseUp}
    >
      {/* Canvas with image and overlays */}
      <div
        ref={canvasRef}
        className="relative"
        style={{
          transform: `translate(${translate.x}px, ${translate.y}px) scale(${scale})`,
          transformOrigin: '0 0',
          transition: isDragging ? 'none' : 'transform 0.3s ease-out',
          willChange: 'transform',
        }}
      >
        {/* Image */}
        <img
          ref={imgRef}
          src={imageSrc}
          alt="P&ID Diagram"
          onLoad={handleImageLoad}
          className="block select-none pointer-events-none"
          style={{
            maxWidth: '100%',
            maxHeight: '100%',
          }}
        />

        {/* Bounding boxes overlay */}
        <div
          className="absolute top-0 left-0"
          style={{
            width: imgDimensions.width ? `${imgDimensions.width}px` : '100%',
            height: imgDimensions.height ? `${imgDimensions.height}px` : '100%',
          }}
        >
          {detections.map((detection) => (
            <BoundingBox
              key={detection.id}
              detection={detection}
              isSelected={selectedDetectionId === detection.id}
              onSelect={() => onSelectDetection(detection.id)}
            />
          ))}
        </div>
      </div>

      {/* Control buttons */}
      <div className="absolute bottom-6 right-6 flex flex-col gap-2 bg-white/90 backdrop-blur-md p-2 rounded-lg shadow-lg border border-gray-200">
        <button
          onClick={handleZoomIn}
          className="w-10 h-10 flex items-center justify-center rounded bg-white hover:bg-gray-100 border border-gray-200 text-gray-700 font-semibold transition-colors"
          title="Zoom In (Ctrl++)"
          aria-label="Zoom in"
        >
          +
        </button>
        <button
          onClick={handleZoomOut}
          className="w-10 h-10 flex items-center justify-center rounded bg-white hover:bg-gray-100 border border-gray-200 text-gray-700 font-semibold transition-colors"
          title="Zoom Out (Ctrl+-)"
          aria-label="Zoom out"
        >
          −
        </button>
        <div className="w-full h-px bg-gray-200 my-1" />
        <button
          onClick={handleReset}
          className="w-10 h-10 flex items-center justify-center rounded bg-white hover:bg-gray-100 border border-gray-200 text-gray-700 text-lg transition-colors"
          title="Reset View"
          aria-label="Reset view"
        >
          ↻
        </button>
        <button
          onClick={handleFitToWindow}
          className="w-10 h-10 flex items-center justify-center rounded bg-white hover:bg-gray-100 border border-gray-200 text-gray-700 text-sm font-semibold transition-colors"
          title="Fit to Window"
          aria-label="Fit to window"
        >
          ⬚
        </button>
      </div>

      {/* Zoom indicator */}
      <div className="absolute top-6 left-6 bg-white/90 backdrop-blur-md px-3 py-2 rounded-lg shadow-lg border border-gray-200 text-sm font-medium text-gray-700">
        {Math.round(scale * 100)}%
      </div>
    </div>
  )
}
