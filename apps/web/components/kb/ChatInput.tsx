'use client'

import { useRef, useState } from 'react'

interface ChatInputProps {
  onSubmit: (question: string) => void
  loading: boolean
  disabled: boolean
}

export function ChatInput({ onSubmit, loading, disabled }: ChatInputProps) {
  const [value, setValue] = useState('')
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  const submit = () => {
    const q = value.trim()
    if (!q || loading || disabled) return
    onSubmit(q)
    setValue('')
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto'
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.nativeEvent.isComposing) return
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      submit()
    }
  }

  const handleInput = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setValue(e.target.value)
    const el = e.target
    el.style.height = 'auto'
    el.style.height = `${Math.min(el.scrollHeight, 160)}px`
  }

  return (
    <div className="border-t border-border bg-panel px-4 py-3">
      <div className={`
        flex items-end gap-2 rounded-lg border bg-background px-3 py-2 transition-colors
        ${disabled ? 'opacity-50 cursor-not-allowed' : 'border-border focus-within:border-primary/60'}
      `}>
        <textarea
          ref={textareaRef}
          value={value}
          onChange={handleInput}
          onKeyDown={handleKeyDown}
          placeholder={disabled ? 'Upload documents to enable querying…' : 'Ask about your plant documents…'}
          disabled={loading || disabled}
          rows={1}
          className="flex-1 resize-none bg-transparent text-sm text-foreground placeholder:text-muted
                     focus:outline-none disabled:cursor-not-allowed leading-relaxed"
          style={{ minHeight: '24px' }}
        />

        <button
          onClick={submit}
          disabled={!value.trim() || loading || disabled}
          aria-label="Send message"
          className="flex-shrink-0 flex h-8 w-8 items-center justify-center rounded-md
                     bg-primary text-white transition-colors
                     hover:bg-primary/90 disabled:opacity-40 disabled:cursor-not-allowed"
        >
          {loading ? (
            <svg className="h-4 w-4 animate-spin" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
            </svg>
          ) : (
            <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                d="M6 12L3.269 3.126A59.768 59.768 0 0121.485 12 59.77 59.77 0 013.27 20.876L5.999 12zm0 0h7.5" />
            </svg>
          )}
        </button>
      </div>

      <p className="mt-1.5 text-center text-[10px] text-muted/60">
        Enter to send · Shift+Enter for new line · Powered by Gemini Flash
      </p>
    </div>
  )
}
