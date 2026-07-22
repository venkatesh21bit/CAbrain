'use client'

import { useCallback, useRef, useState } from 'react'

interface UploadZoneProps {
  onFiles: (files: File[]) => void
  uploading: boolean
}

const ACCEPTED = [
  '.pdf', '.docx', '.doc', '.xlsx', '.xls',
  '.csv', '.txt', '.png', '.jpg', '.jpeg', '.tiff',
]

const ACCEPTED_MIME = [
  'application/pdf',
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  'application/msword',
  'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
  'application/vnd.ms-excel',
  'text/csv',
  'text/plain',
  'image/png',
  'image/jpeg',
  'image/tiff',
]

export function UploadZone({ onFiles, uploading }: UploadZoneProps) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [dragging, setDragging] = useState(false)

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault()
      setDragging(false)
      const files = Array.from(e.dataTransfer.files).filter((f) =>
        ACCEPTED_MIME.includes(f.type) ||
        ACCEPTED.some((ext) => f.name.toLowerCase().endsWith(ext))
      )
      if (files.length) onFiles(files)
    },
    [onFiles],
  )

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files ?? [])
    if (files.length) onFiles(files)
    if (inputRef.current) inputRef.current.value = ''
  }

  return (
    <div
      onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
      onDragLeave={() => setDragging(false)}
      onDrop={handleDrop}
      onClick={() => !uploading && inputRef.current?.click()}
      className={`
        flex flex-col items-center justify-center gap-3 rounded-lg border-2 border-dashed
        px-6 py-10 cursor-pointer select-none transition-colors
        ${dragging
          ? 'border-primary bg-primary/5'
          : 'border-border hover:border-primary/50 hover:bg-primary/5'
        }
        ${uploading ? 'pointer-events-none opacity-60' : ''}
      `}
    >
      <input
        ref={inputRef}
        type="file"
        multiple
        accept={ACCEPTED.join(',')}
        className="hidden"
        onChange={handleChange}
        disabled={uploading}
      />

      {/* Icon */}
      <div className="flex h-12 w-12 items-center justify-center rounded-full bg-primary/10">
        <svg className="h-6 w-6 text-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5}
            d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5m-13.5-9L12 3m0 0l4.5 4.5M12 3v13.5" />
        </svg>
      </div>

      <div className="text-center">
        <p className="text-sm font-medium text-foreground">
          {uploading ? 'Uploading...' : 'Drop documents here or click to browse'}
        </p>
        <p className="mt-1 text-xs text-muted">
          PDF, DOCX, XLSX, CSV, TXT, PNG, JPG — up to 50 MB each
        </p>
      </div>

      {/* Format chips */}
      <div className="flex flex-wrap justify-center gap-1.5">
        {['PDF', 'DOCX', 'XLSX', 'CSV', 'PNG', 'JPG'].map((fmt) => (
          <span
            key={fmt}
            className="rounded px-2 py-0.5 font-mono text-[10px] font-semibold
                       bg-border/60 text-muted tracking-wide"
          >
            {fmt}
          </span>
        ))}
      </div>
    </div>
  )
}
