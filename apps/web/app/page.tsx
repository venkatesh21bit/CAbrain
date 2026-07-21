'use client'

import { useRef, useEffect, useState } from 'react'

interface Detection {
  id: string
  bbox: [number, number, number, number]
  tag: string
  category: string
  group: string
  confidence: number
}

export default function Home() {
  const fileInputRef = useRef<HTMLInputElement>(null)
  const containerRef = useRef<HTMLDivElement>(null)
  const canvasRef = useRef<HTMLDivElement>(null)
  const imgRef = useRef<HTMLImageElement>(null)

  const [image, setImage] = useState<string | null>(null)
  const [detections, setDetections] = useState<Detection[]>([])
  const [selectedDetectionId, setSelectedDetectionId] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const [scale, setScale] = useState(1)
  const [translate, setTranslate] = useState({ x: 0, y: 0 })
  const [isDragging, setIsDragging] = useState(false)
  const [dragStart, setDragStart] = useState({ x: 0, y: 0 })
  const [imgDimensions, setImgDimensions] = useState({ width: 0, height: 0 })
  const [filter, setFilter] = useState<'all' | 'Equipment' | 'Valve' | 'Instrument'>('all')
  const [searchQuery, setSearchQuery] = useState('')

  // Handle image load
  const handleImageLoad = (e: React.SyntheticEvent<HTMLImageElement>) => {
    const img = e.currentTarget
    const naturalWidth = img.naturalWidth
    const naturalHeight = img.naturalHeight
    setImgDimensions({ width: naturalWidth, height: naturalHeight })

    if (containerRef.current) {
      const containerWidth = containerRef.current.clientWidth
      const containerHeight = containerRef.current.clientHeight
      const scaleX = containerWidth / naturalWidth
      const scaleY = containerHeight / naturalHeight
      const initialScale = Math.min(scaleX, scaleY) * 0.95

      setScale(initialScale)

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

      const rect = container.getBoundingClientRect()
      const mouseX = e.clientX - rect.left
      const mouseY = e.clientY - rect.top

      const pointX = (mouseX - translate.x) / scale
      const pointY = (mouseY - translate.y) / scale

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

  // Upload handler
  const handleFileUpload = async (file: File) => {
    const objUrl = URL.createObjectURL(file)
    setImage(objUrl)
    setIsLoading(true)

    const formData = new FormData()
    formData.append('file', file)

    try {
      const response = await fetch('http://127.0.0.1:8000/api/detect', {
        method: 'POST',
        body: formData,
      })
      const data = await response.json()

      if (data.status === 'success') {
        setDetections(data.detections)
      }
    } catch (err) {
      console.error('Error during detection:', err)
    } finally {
      setIsLoading(false)
    }
  }

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file) {
      handleFileUpload(file)
    }
    if (fileInputRef.current) {
      fileInputRef.current.value = ''
    }
  }

  // Pan handlers
  const handleMouseDown = (e: React.MouseEvent) => {
    if (e.button !== 0) return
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

  // Filter detections
  const filteredDetections = detections.filter((d) => {
    const matchFilter = filter === 'all' || d.group === filter
    const matchSearch =
      d.tag.toLowerCase().includes(searchQuery.toLowerCase()) ||
      d.category.toLowerCase().includes(searchQuery.toLowerCase())
    return matchFilter && matchSearch
  })

  // Group detections
  const groupedDetections: Record<string, Detection[]> = {}
  filteredDetections.forEach((d) => {
    if (!groupedDetections[d.group]) {
      groupedDetections[d.group] = []
    }
    groupedDetections[d.group].push(d)
  })

  const getConfidenceColor = (confidence: number) => {
    if (confidence >= 0.9) return 'text-green-600'
    if (confidence >= 0.8) return 'text-amber-600'
    return 'text-red-600'
  }

  const getGroupColor = (group: string) => {
    switch (group) {
      case 'Valve':
        return 'bg-red-50 border-red-200'
      case 'Instrument':
        return 'bg-blue-50 border-blue-200'
      case 'Equipment':
      default:
        return 'bg-green-50 border-green-200'
    }
  }

  return (
    <div className="flex flex-col h-screen bg-gray-50">
      {/* Navbar */}
      <nav className="h-16 bg-white border-b border-gray-200 flex items-center justify-between px-6 shadow-sm">
        <div className="flex items-center gap-3">
          <div className="text-2xl">🔍</div>
          <h1 className="text-xl font-semibold text-gray-900">P&ID Verification</h1>
        </div>

        <button
          onClick={() => fileInputRef.current?.click()}
          disabled={isLoading}
          className="px-4 py-2 bg-indigo-600 hover:bg-indigo-700 disabled:bg-indigo-400 text-white font-medium rounded-lg transition-colors flex items-center gap-2"
        >
          {isLoading ? (
            <>
              <svg
                className="w-4 h-4 animate-spin"
                fill="none"
                viewBox="0 0 24 24"
              >
                <circle
                  className="opacity-25"
                  cx="12"
                  cy="12"
                  r="10"
                  stroke="currentColor"
                  strokeWidth="4"
                />
                <path
                  className="opacity-75"
                  fill="currentColor"
                  d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                />
              </svg>
              Detecting...
            </>
          ) : (
            <>
              <svg
                className="w-4 h-4"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M12 4v16m8-8H4"
                />
              </svg>
              Upload Diagram
            </>
          )}
        </button>

        <input
          ref={fileInputRef}
          type="file"
          accept="image/*"
          onChange={handleFileChange}
          className="hidden"
        />
      </nav>

      <div className="flex flex-1 overflow-hidden">
        {/* Main Viewer */}
        <div
          ref={containerRef}
          className="flex-1 bg-gradient-to-br from-gray-100 to-gray-200 relative overflow-hidden cursor-grab active:cursor-grabbing"
          onMouseDown={handleMouseDown}
          onMouseMove={handleMouseMove}
          onMouseUp={() => setIsDragging(false)}
          onMouseLeave={() => setIsDragging(false)}
        >
          {image ? (
            <>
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
                <img
                  ref={imgRef}
                  src={image}
                  alt="P&ID Diagram"
                  onLoad={handleImageLoad}
                  className="block select-none pointer-events-none"
                  style={{
                    maxWidth: '100%',
                    maxHeight: '100%',
                  }}
                />

                <div
                  className="absolute top-0 left-0"
                  style={{
                    width: imgDimensions.width ? `${imgDimensions.width}px` : '100%',
                    height: imgDimensions.height ? `${imgDimensions.height}px` : '100%',
                  }}
                >
                  {detections.map((detection) => {
                    const [x1, y1, x2, y2] = detection.bbox
                    const width = x2 - x1
                    const height = y2 - y1

                    let bgColor = 'rgba(34, 197, 94, 0.15)'
                    let borderColor = 'rgba(34, 197, 94, 0.8)'

                    if (detection.group === 'Valve') {
                      bgColor = 'rgba(239, 68, 68, 0.15)'
                      borderColor = 'rgba(239, 68, 68, 0.8)'
                    } else if (detection.group === 'Instrument') {
                      bgColor = 'rgba(99, 102, 241, 0.15)'
                      borderColor = 'rgba(99, 102, 241, 0.8)'
                    }

                    return (
                      <div
                        key={detection.id}
                        onClick={() => setSelectedDetectionId(detection.id)}
                        className={`absolute transition-all duration-200 cursor-pointer group ${
                          selectedDetectionId === detection.id ? 'z-50' : 'z-10'
                        }`}
                        style={{
                          left: `${x1}px`,
                          top: `${y1}px`,
                          width: `${width}px`,
                          height: `${height}px`,
                          backgroundColor: bgColor,
                          border: `2px solid ${borderColor}`,
                          boxShadow: selectedDetectionId === detection.id
                            ? `0 0 0 4px rgba(255, 255, 255, 0.8), 0 0 15px rgba(0,0,0,0.3), inset 0 0 0 2px ${borderColor}`
                            : 'none',
                        }}
                      >
                        <div
                          className={`absolute bottom-full left-1/2 -translate-x-1/2 mb-2 px-2 py-1 bg-white/95 backdrop-blur-md rounded shadow-lg border border-gray-200 text-xs font-semibold whitespace-nowrap pointer-events-none transition-opacity duration-200 ${
                            selectedDetectionId === detection.id
                              ? 'opacity-100 visible'
                              : 'opacity-0 invisible group-hover:opacity-100 group-hover:visible'
                          }`}
                        >
                          <div className="font-semibold text-gray-900">{detection.tag}</div>
                          <div className="text-gray-600">
                            {detection.category} • {Math.round(detection.confidence * 100)}%
                          </div>
                        </div>

                        {selectedDetectionId === detection.id && (
                          <>
                            <div className="absolute top-0 left-0 w-1.5 h-1.5 bg-blue-500 -translate-x-1 -translate-y-1" />
                            <div className="absolute top-0 right-0 w-1.5 h-1.5 bg-blue-500 translate-x-1 -translate-y-1" />
                            <div className="absolute bottom-0 left-0 w-1.5 h-1.5 bg-blue-500 -translate-x-1 translate-y-1" />
                            <div className="absolute bottom-0 right-0 w-1.5 h-1.5 bg-blue-500 translate-x-1 translate-y-1" />
                          </>
                        )}
                      </div>
                    )
                  })}
                </div>
              </div>

              {/* Control buttons */}
              <div className="absolute bottom-6 right-6 flex flex-col gap-2 bg-white/90 backdrop-blur-md p-2 rounded-lg shadow-lg border border-gray-200">
                <button
                  onClick={handleZoomIn}
                  className="w-10 h-10 flex items-center justify-center rounded bg-white hover:bg-gray-100 border border-gray-200 text-gray-700 font-semibold transition-colors"
                  title="Zoom In"
                >
                  +
                </button>
                <button
                  onClick={handleZoomOut}
                  className="w-10 h-10 flex items-center justify-center rounded bg-white hover:bg-gray-100 border border-gray-200 text-gray-700 font-semibold transition-colors"
                  title="Zoom Out"
                >
                  −
                </button>
                <div className="w-full h-px bg-gray-200 my-1" />
                <button
                  onClick={handleReset}
                  className="w-10 h-10 flex items-center justify-center rounded bg-white hover:bg-gray-100 border border-gray-200 text-gray-700 text-lg transition-colors"
                  title="Reset View"
                >
                  ↻
                </button>
                <button
                  onClick={handleReset}
                  className="w-10 h-10 flex items-center justify-center rounded bg-white hover:bg-gray-100 border border-gray-200 text-gray-700 text-sm font-semibold transition-colors"
                  title="Fit to Window"
                >
                  ⬚
                </button>
              </div>

              {/* Zoom indicator */}
              <div className="absolute top-6 left-6 bg-white/90 backdrop-blur-md px-3 py-2 rounded-lg shadow-lg border border-gray-200 text-sm font-medium text-gray-700">
                {Math.round(scale * 100)}%
              </div>
            </>
          ) : (
            <div className="flex items-center justify-center h-full">
              <p className="text-gray-500 text-lg">Upload a P&ID Diagram to begin verification</p>
            </div>
          )}
        </div>

        {/* Sidebar */}
        <aside className="w-96 bg-white border-l border-gray-200 flex flex-col shadow-sm">
          <div className="px-6 py-4 border-b border-gray-200">
            <div className="flex items-center justify-between mb-1">
              <h2 className="text-lg font-semibold text-gray-900">Extracted Graph</h2>
              <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-semibold bg-indigo-100 text-indigo-700">
                {filteredDetections.length}
              </span>
            </div>
            <p className="text-sm text-gray-500">{detections.length} total detections</p>
          </div>

          <div className="flex gap-2 px-6 py-3 border-b border-gray-200 overflow-x-auto">
            {(['all', 'Equipment', 'Valve', 'Instrument'] as const).map((tab) => (
              <button
                key={tab}
                onClick={() => setFilter(tab)}
                className={`px-3 py-1 text-sm font-medium rounded transition-colors whitespace-nowrap ${
                  filter === tab
                    ? 'bg-indigo-100 text-indigo-700'
                    : 'text-gray-600 hover:bg-gray-100'
                }`}
              >
                {tab === 'all' ? 'All' : tab}
              </button>
            ))}
          </div>

          <div className="px-6 py-3 border-b border-gray-200">
            <input
              type="text"
              placeholder="Search tags & categories..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
            />
          </div>

          <div className="flex-1 overflow-y-auto">
            {isLoading ? (
              <div className="flex items-center justify-center h-full">
                <div className="text-center">
                  <svg
                    className="w-8 h-8 animate-spin text-indigo-600 mx-auto mb-2"
                    fill="none"
                    viewBox="0 0 24 24"
                  >
                    <circle
                      className="opacity-25"
                      cx="12"
                      cy="12"
                      r="10"
                      stroke="currentColor"
                      strokeWidth="4"
                    />
                    <path
                      className="opacity-75"
                      fill="currentColor"
                      d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                    />
                  </svg>
                  <p className="text-sm text-gray-600 font-medium">Running detection...</p>
                </div>
              </div>
            ) : filteredDetections.length === 0 ? (
              <div className="flex items-center justify-center h-full">
                <p className="text-gray-500 text-sm">No detections found</p>
              </div>
            ) : (
              <div className="p-4 space-y-4">
                {Object.entries(groupedDetections)
                  .sort(([a], [b]) => a.localeCompare(b))
                  .map(([groupName, items]) => (
                    <div key={groupName} className="space-y-2">
                      <div className="px-3 py-2 text-xs font-semibold text-gray-600 uppercase tracking-wider">
                        {groupName} ({items.length})
                      </div>
                      <div className="space-y-2">
                        {items.map((detection) => (
                          <button
                            key={detection.id}
                            onClick={() => setSelectedDetectionId(detection.id)}
                            className={`w-full text-left px-3 py-2 rounded-lg border-2 transition-all ${
                              selectedDetectionId === detection.id
                                ? `${getGroupColor(detection.group)} border-current shadow-md`
                                : 'border-transparent bg-gray-50 hover:bg-gray-100'
                            }`}
                          >
                            <div className="flex items-start justify-between gap-2">
                              <div className="min-w-0 flex-1">
                                <div className="font-semibold text-gray-900 text-sm truncate">
                                  {detection.tag}
                                </div>
                                <div className="text-xs text-gray-600">{detection.category}</div>
                              </div>
                              <div
                                className={`font-semibold text-sm flex-shrink-0 ${getConfidenceColor(
                                  detection.confidence
                                )}`}
                              >
                                {Math.round(detection.confidence * 100)}%
                              </div>
                            </div>
                          </button>
                        ))}
                      </div>
                    </div>
                  ))}
              </div>
            )}
          </div>
        </aside>
      </div>
    </div>
  )
}
