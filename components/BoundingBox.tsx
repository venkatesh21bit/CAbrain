'use client'

import { useMemo } from 'react'

interface Detection {
  id: string
  bbox: [number, number, number, number]
  tag: string
  category: string
  group: string
  confidence: number
}

interface BoundingBoxProps {
  detection: Detection
  isSelected: boolean
  onSelect: () => void
}

export default function BoundingBox({
  detection,
  isSelected,
  onSelect,
}: BoundingBoxProps) {
  const [x1, y1, x2, y2] = detection.bbox
  const width = x2 - x1
  const height = y2 - y1

  const boxStyle = useMemo(() => {
    let bgColor = 'rgba(34, 197, 94, 0.15)'
    let borderColor = 'rgba(34, 197, 94, 0.8)'

    if (detection.group === 'Valve') {
      bgColor = 'rgba(239, 68, 68, 0.15)'
      borderColor = 'rgba(239, 68, 68, 0.8)'
    } else if (detection.group === 'Instrument') {
      bgColor = 'rgba(99, 102, 241, 0.15)'
      borderColor = 'rgba(99, 102, 241, 0.8)'
    }

    return { bgColor, borderColor }
  }, [detection.group])

  return (
    <div
      onClick={(e) => {
        e.stopPropagation()
        onSelect()
      }}
      className={`absolute transition-all duration-200 cursor-pointer group ${
        isSelected ? 'z-50' : 'z-10'
      }`}
      style={{
        left: `${x1}px`,
        top: `${y1}px`,
        width: `${width}px`,
        height: `${height}px`,
        backgroundColor: boxStyle.bgColor,
        border: `2px solid ${boxStyle.borderColor}`,
        boxShadow: isSelected
          ? `0 0 0 4px rgba(255, 255, 255, 0.8), 0 0 15px rgba(0,0,0,0.3), inset 0 0 0 2px ${boxStyle.borderColor}`
          : 'none',
      }}
    >
      {/* Tooltip on hover/selected */}
      <div
        className={`absolute bottom-full left-1/2 -translate-x-1/2 mb-2 px-2 py-1 bg-white/95 backdrop-blur-md rounded shadow-lg border border-gray-200 text-xs font-semibold whitespace-nowrap pointer-events-none transition-opacity duration-200 ${
          isSelected
            ? 'opacity-100 visible'
            : 'opacity-0 invisible group-hover:opacity-100 group-hover:visible'
        }`}
      >
        <span className="block font-semibold text-gray-900">{detection.tag}</span>
        <span className="text-gray-600">
          {detection.category} • {Math.round(detection.confidence * 100)}%
        </span>
      </div>

      {/* Corner indicators for selected */}
      {isSelected && (
        <>
          <div className="absolute top-0 left-0 w-1.5 h-1.5 bg-blue-500 -translate-x-1 -translate-y-1" />
          <div className="absolute top-0 right-0 w-1.5 h-1.5 bg-blue-500 translate-x-1 -translate-y-1" />
          <div className="absolute bottom-0 left-0 w-1.5 h-1.5 bg-blue-500 -translate-x-1 translate-y-1" />
          <div className="absolute bottom-0 right-0 w-1.5 h-1.5 bg-blue-500 translate-x-1 translate-y-1" />
        </>
      )}
    </div>
  )
}
