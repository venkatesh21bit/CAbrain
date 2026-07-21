'use client'

import { useMemo, useState } from 'react'

interface Detection {
  id: string
  bbox: [number, number, number, number]
  tag: string
  category: string
  group: string
  confidence: number
}

interface SidebarProps {
  detections: Detection[]
  selectedDetectionId: string | null
  onSelectDetection: (id: string) => void
  isLoading: boolean
}

export default function Sidebar({
  detections,
  selectedDetectionId,
  onSelectDetection,
  isLoading,
}: SidebarProps) {
  const [filter, setFilter] = useState<'all' | 'Equipment' | 'Valve' | 'Instrument'>('all')
  const [searchQuery, setSearchQuery] = useState('')

  const filteredDetections = useMemo(() => {
    return detections.filter((d) => {
      const matchFilter = filter === 'all' || d.group === filter
      const matchSearch =
        d.tag.toLowerCase().includes(searchQuery.toLowerCase()) ||
        d.category.toLowerCase().includes(searchQuery.toLowerCase())
      return matchFilter && matchSearch
    })
  }, [detections, filter, searchQuery])

  const groupedDetections = useMemo(() => {
    const groups: Record<string, Detection[]> = {}
    filteredDetections.forEach((d) => {
      if (!groups[d.group]) {
        groups[d.group] = []
      }
      groups[d.group].push(d)
    })
    return groups
  }, [filteredDetections])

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
    <aside className="w-96 bg-white border-l border-gray-200 flex flex-col shadow-sm">
      {/* Header */}
      <div className="px-6 py-4 border-b border-gray-200">
        <div className="flex items-center justify-between mb-1">
          <h2 className="text-lg font-semibold text-gray-900">Extracted Graph</h2>
          <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-semibold bg-indigo-100 text-indigo-700">
            {filteredDetections.length}
          </span>
        </div>
        <p className="text-sm text-gray-500">
          {detections.length} total detections
        </p>
      </div>

      {/* Tabs */}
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

      {/* Search */}
      <div className="px-6 py-3 border-b border-gray-200">
        <input
          type="text"
          placeholder="Search tags & categories..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
        />
      </div>

      {/* Components List */}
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
                        onClick={() => onSelectDetection(detection.id)}
                        className={`w-full text-left px-3 py-2 rounded-lg border-2 transition-all ${
                          selectedDetectionId === detection.id
                            ? `${getGroupColor(
                                detection.group
                              )} border-current shadow-md`
                            : 'border-transparent bg-gray-50 hover:bg-gray-100'
                        }`}
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div className="min-w-0 flex-1">
                            <div className="font-semibold text-gray-900 text-sm truncate">
                              {detection.tag}
                            </div>
                            <div className="text-xs text-gray-600">
                              {detection.category}
                            </div>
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
  )
}
