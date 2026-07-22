'use client'

import { useState } from 'react'
import type { KBDocument, MaintenanceResult, RCAResult } from '../../lib/types'
import { DocumentViewer } from './DocumentViewer'

interface RCAPanelProps {
  documents: KBDocument[]
}

type Mode = 'rca' | 'maintenance'
type Status = 'idle' | 'loading' | 'done' | 'error'

const PRIORITY_STYLES: Record<string, string> = {
  critical: 'bg-valve/15 text-valve border-valve/30',
  high:     'bg-valve/10 text-valve border-valve/20',
  medium:   'bg-opc/12 text-opc border-opc/25',
  low:      'bg-equipment/12 text-equipment border-equipment/25',
}
const TASK_TYPE_STYLES: Record<string, string> = {
  predictive:  'bg-primary/10 text-primary',
  preventive:  'bg-instrument/12 text-instrument',
  corrective:  'bg-valve/12 text-valve',
  inspection:  'bg-opc/12 text-opc',
}

export function RCAPanel({ documents }: RCAPanelProps) {
  const [mode, setMode]               = useState<Mode>('rca')
  const [status, setStatus]           = useState<Status>('idle')
  const [error, setError]             = useState<string | null>(null)
  const [rcaResult, setRcaResult]     = useState<RCAResult | null>(null)
  const [maintResult, setMaintResult] = useState<MaintenanceResult | null>(null)
  const [viewerDoc, setViewerDoc]     = useState<KBDocument | null>(null)

  // RCA form
  const [equipmentId, setEquipmentId]     = useState('')
  const [symptoms, setSymptoms]           = useState('')
  const [conditions, setConditions]       = useState('Normal operating conditions')

  // Maintenance form
  const [equipmentIds, setEquipmentIds]   = useState('')
  const [timeframe, setTimeframe]         = useState('next 30 days')

  const readyDocs = documents.filter((d) => d.status === 'ready')

  const handleOpenDoc = (docName: string) => {
    const doc = readyDocs.find((d) => d.name === docName)
    if (doc) setViewerDoc(doc)
  }

  const runRCA = async () => {
    if (!equipmentId.trim() || !symptoms.trim()) return
    setStatus('loading'); setError(null); setRcaResult(null)
    try {
      const res = await fetch('/api/kb/rca', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ equipment_id: equipmentId, symptoms, operating_conditions: conditions }),
      })
      if (!res.ok) { const e = await res.json(); throw new Error(e.detail ?? 'RCA failed') }
      setRcaResult(await res.json())
      setStatus('done')
    } catch (e) {
      setError((e as Error).message); setStatus('error')
    }
  }

  const runMaintenance = async () => {
    const ids = equipmentIds.split(',').map((s) => s.trim()).filter(Boolean)
    if (!ids.length) return
    setStatus('loading'); setError(null); setMaintResult(null)
    try {
      const res = await fetch('/api/kb/maintenance', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ equipment_ids: ids, timeframe }),
      })
      if (!res.ok) { const e = await res.json(); throw new Error(e.detail ?? 'Schedule failed') }
      setMaintResult(await res.json())
      setStatus('done')
    } catch (e) {
      setError((e as Error).message); setStatus('error')
    }
  }

  return (
    <>
      <div className="flex h-full flex-col gap-4 overflow-y-auto p-4">
        {/* Mode tabs */}
        <div className="flex gap-1 rounded-lg border border-border bg-canvas p-1">
          {(['rca', 'maintenance'] as Mode[]).map((m) => (
            <button
              key={m}
              onClick={() => { setMode(m); setStatus('idle'); setError(null) }}
              className={`flex-1 rounded py-1.5 text-xs font-semibold transition-colors ${
                mode === m ? 'bg-panel text-foreground shadow-sm' : 'text-muted hover:text-foreground'
              }`}
            >
              {m === 'rca' ? 'Root Cause Analysis' : 'Maintenance Schedule'}
            </button>
          ))}
        </div>

        {readyDocs.length === 0 && (
          <div className="rounded-lg border border-border bg-canvas px-4 py-3 text-xs text-muted">
            Upload and ingest documents to provide the agent with plant knowledge.
          </div>
        )}

        {/* ── RCA form ─────────────────────────────────────────────────────── */}
        {mode === 'rca' && (
          <div className="flex flex-col gap-3">
            <div>
              <label className="mb-1 block text-xs font-semibold text-foreground">Equipment ID</label>
              <input
                value={equipmentId}
                onChange={(e) => setEquipmentId(e.target.value)}
                placeholder="e.g. 20-P-1001A, PUMP-101"
                className="w-full rounded border border-border bg-canvas px-3 py-2 text-sm text-foreground placeholder:text-muted focus:border-primary/60 focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-foreground">Reported Symptoms</label>
              <textarea
                value={symptoms}
                onChange={(e) => setSymptoms(e.target.value)}
                rows={3}
                placeholder="Describe the fault, abnormal readings, unusual noises, alarms triggered..."
                className="w-full resize-none rounded border border-border bg-canvas px-3 py-2 text-sm text-foreground placeholder:text-muted focus:border-primary/60 focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-foreground">Operating Conditions</label>
              <input
                value={conditions}
                onChange={(e) => setConditions(e.target.value)}
                placeholder="e.g. High temperature, low flow, startup sequence"
                className="w-full rounded border border-border bg-canvas px-3 py-2 text-sm text-foreground placeholder:text-muted focus:border-primary/60 focus:outline-none"
              />
            </div>
            <button
              onClick={runRCA}
              disabled={status === 'loading' || !equipmentId.trim() || !symptoms.trim()}
              className="flex items-center justify-center gap-2 rounded bg-primary px-4 py-2 text-sm font-semibold text-primary-foreground transition-opacity hover:opacity-90 disabled:opacity-50"
            >
              {status === 'loading' && mode === 'rca' ? (
                <>
                  <svg className="animate-spin" width="14" height="14" viewBox="0 0 24 24" fill="none"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/></svg>
                  Analyzing...
                </>
              ) : 'Run RCA'}
            </button>
          </div>
        )}

        {/* ── Maintenance form ─────────────────────────────────────────────── */}
        {mode === 'maintenance' && (
          <div className="flex flex-col gap-3">
            <div>
              <label className="mb-1 block text-xs font-semibold text-foreground">Equipment IDs</label>
              <input
                value={equipmentIds}
                onChange={(e) => setEquipmentIds(e.target.value)}
                placeholder="Comma-separated: 20-P-1001A, 20-VA50, ZS-2002"
                className="w-full rounded border border-border bg-canvas px-3 py-2 text-sm text-foreground placeholder:text-muted focus:border-primary/60 focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-foreground">Planning Timeframe</label>
              <select
                value={timeframe}
                onChange={(e) => setTimeframe(e.target.value)}
                className="w-full rounded border border-border bg-canvas px-3 py-2 text-sm text-foreground focus:border-primary/60 focus:outline-none"
              >
                <option>next 7 days</option>
                <option>next 30 days</option>
                <option>next 90 days</option>
                <option>next 6 months</option>
                <option>next 12 months</option>
              </select>
            </div>
            <button
              onClick={runMaintenance}
              disabled={status === 'loading' || !equipmentIds.trim()}
              className="flex items-center justify-center gap-2 rounded bg-primary px-4 py-2 text-sm font-semibold text-primary-foreground transition-opacity hover:opacity-90 disabled:opacity-50"
            >
              {status === 'loading' && mode === 'maintenance' ? (
                <>
                  <svg className="animate-spin" width="14" height="14" viewBox="0 0 24 24" fill="none"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/></svg>
                  Generating...
                </>
              ) : 'Generate Schedule'}
            </button>
          </div>
        )}

        {/* Error */}
        {status === 'error' && error && (
          <div className="rounded border border-valve/30 bg-valve/10 px-3 py-2 text-xs text-valve">{error}</div>
        )}

        {/* ── RCA Results ───────────────────────────────────────────────────── */}
        {status === 'done' && rcaResult && mode === 'rca' && (
          <div className="flex flex-col gap-4">
            {/* Summary */}
            <div className="rounded-lg border border-border bg-panel px-4 py-3">
              <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-muted">RCA Summary</p>
              <p className="text-sm leading-relaxed text-foreground">{rcaResult.analysis.rca_summary}</p>
              <div className="mt-2 flex items-center gap-3">
                <span className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold border ${PRIORITY_STYLES[rcaResult.analysis.recurrence_risk] ?? ''}`}>
                  {rcaResult.analysis.recurrence_risk.toUpperCase()} RECURRENCE RISK
                </span>
                <span className="text-xs text-muted">
                  Est. downtime: {rcaResult.analysis.estimated_downtime_hours}h
                </span>
              </div>
            </div>

            {/* Probable causes */}
            <Section title={`Probable Causes (${rcaResult.analysis.probable_causes.length})`}>
              {rcaResult.analysis.probable_causes.map((c) => (
                <div key={c.rank} className="rounded border border-border bg-canvas px-3 py-2.5">
                  <div className="mb-1 flex items-center gap-2">
                    <span className="flex h-5 w-5 items-center justify-center rounded-full bg-primary/15 text-[10px] font-bold text-primary">
                      {c.rank}
                    </span>
                    <span className="text-sm font-semibold text-foreground">{c.cause}</span>
                    <span className="ml-auto text-xs text-muted">{Math.round(c.confidence * 100)}%</span>
                  </div>
                  <p className="pl-7 text-xs leading-relaxed text-muted">{c.evidence}</p>
                </div>
              ))}
            </Section>

            {/* Immediate actions */}
            {rcaResult.analysis.immediate_actions.length > 0 && (
              <Section title="Immediate Actions">
                <ol className="list-none space-y-1">
                  {rcaResult.analysis.immediate_actions.map((a, i) => (
                    <li key={i} className="flex items-start gap-2 text-xs text-foreground">
                      <span className="mt-0.5 flex h-4 w-4 flex-shrink-0 items-center justify-center rounded bg-valve/15 text-[9px] font-bold text-valve">{i + 1}</span>
                      {a}
                    </li>
                  ))}
                </ol>
              </Section>
            )}

            {/* Maintenance recommendations */}
            {rcaResult.analysis.maintenance_recommendations.length > 0 && (
              <Section title="Maintenance Recommendations">
                <div className="space-y-1.5">
                  {rcaResult.analysis.maintenance_recommendations.map((r, i) => (
                    <div key={i} className="flex items-start gap-2">
                      <span className={`mt-0.5 flex-shrink-0 rounded-full border px-2 py-0.5 text-[9px] font-bold ${PRIORITY_STYLES[r.priority] ?? ''}`}>
                        {r.priority.toUpperCase()}
                      </span>
                      <div>
                        <p className="text-xs text-foreground">{r.action}</p>
                        <p className="text-[10px] text-muted">{r.timeframe}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </Section>
            )}

            {/* Parts to inspect */}
            {rcaResult.analysis.parts_to_inspect.length > 0 && (
              <Section title="Parts to Inspect">
                <div className="flex flex-wrap gap-1.5">
                  {rcaResult.analysis.parts_to_inspect.map((p) => (
                    <span key={p} className="rounded border border-border bg-canvas px-2 py-0.5 font-mono text-[11px] text-muted">{p}</span>
                  ))}
                </div>
              </Section>
            )}

            {/* Relevant docs with open links */}
            {rcaResult.analysis.relevant_documents.length > 0 && (
              <Section title="Cited Documents">
                <div className="space-y-1">
                  {rcaResult.analysis.relevant_documents.map((name) => {
                    const doc = readyDocs.find((d) => d.name === name || d.name.includes(name))
                    return (
                      <div key={name} className="flex items-center justify-between gap-2 rounded border border-border bg-canvas px-3 py-1.5">
                        <span className="truncate font-mono text-xs text-foreground">{name}</span>
                        {doc && (
                          <button
                            onClick={() => handleOpenDoc(doc.name)}
                            className="flex-shrink-0 text-[10px] text-primary hover:underline"
                          >
                            Open
                          </button>
                        )}
                      </div>
                    )
                  })}
                </div>
              </Section>
            )}

            {/* Source chunks */}
            {rcaResult.sources.length > 0 && (
              <Section title={`Retrieved Chunks (${rcaResult.sources.length})`}>
                <div className="space-y-1">
                  {rcaResult.sources.map((s, i) => {
                    const doc = readyDocs.find((d) => d.id === s.doc_id)
                    return (
                      <div key={i} className="flex items-center gap-2 rounded border border-border bg-canvas px-3 py-1.5">
                        <span className="min-w-0 flex-1 truncate font-mono text-xs text-primary">{s.source}</span>
                        <span className="flex-shrink-0 text-[10px] text-muted">p.{s.page}</span>
                        {doc && (
                          <button onClick={() => { setViewerDoc(doc) }} className="flex-shrink-0 text-[10px] text-primary hover:underline">
                            Open
                          </button>
                        )}
                      </div>
                    )
                  })}
                </div>
              </Section>
            )}
          </div>
        )}

        {/* ── Maintenance Results ───────────────────────────────────────────── */}
        {status === 'done' && maintResult && mode === 'maintenance' && (
          <div className="flex flex-col gap-4">
            {/* Risk summary */}
            <div className="grid grid-cols-3 gap-2">
              <StatCard label="High-Risk Equipment" value={String(maintResult.schedule.risk_summary.high_risk_equipment.length)} accent="valve" />
              <StatCard label="Overdue Items" value={String(maintResult.schedule.risk_summary.overdue_items.length)} accent="opc" />
              <StatCard label="Est. Cost" value={`$${(maintResult.schedule.risk_summary.cost_estimate_usd ?? 0).toLocaleString()}`} accent="equipment" />
            </div>

            {/* Schedule tasks */}
            <Section title={`Schedule (${maintResult.schedule.schedule.length} tasks)`}>
              <div className="space-y-2">
                {maintResult.schedule.schedule.map((task, i) => (
                  <div key={i} className="rounded border border-border bg-canvas px-3 py-2.5">
                    <div className="mb-1.5 flex items-start justify-between gap-2">
                      <div>
                        <p className="text-xs font-semibold text-foreground">{task.task}</p>
                        <p className="text-[10px] font-mono text-muted">{task.equipment_id}</p>
                      </div>
                      <span className={`flex-shrink-0 rounded border px-2 py-0.5 text-[9px] font-bold ${PRIORITY_STYLES[task.priority] ?? ''}`}>
                        {task.priority.toUpperCase()}
                      </span>
                    </div>
                    <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
                      <span className={`rounded px-1.5 py-0.5 text-[9px] font-semibold ${TASK_TYPE_STYLES[task.type] ?? 'bg-border text-muted'}`}>
                        {task.type}
                      </span>
                      <span className="text-[10px] text-muted">Due: {task.due_date}</span>
                      <span className="text-[10px] text-muted">{task.estimated_hours}h est.</span>
                    </div>
                    {task.procedure_reference && (
                      <p className="mt-1 text-[10px] text-muted">Ref: {task.procedure_reference}</p>
                    )}
                  </div>
                ))}
              </div>
            </Section>

            {/* Recommendations */}
            {maintResult.schedule.recommendations.length > 0 && (
              <Section title="Recommendations">
                <ul className="space-y-1">
                  {maintResult.schedule.recommendations.map((r, i) => (
                    <li key={i} className="flex items-start gap-2 text-xs text-foreground">
                      <span className="mt-1 h-1.5 w-1.5 flex-shrink-0 rounded-full bg-primary" />
                      {r}
                    </li>
                  ))}
                </ul>
              </Section>
            )}
          </div>
        )}
      </div>

      {viewerDoc && (
        <DocumentViewer doc={viewerDoc} onClose={() => setViewerDoc(null)} />
      )}
    </>
  )
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div>
      <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted">{title}</p>
      {children}
    </div>
  )
}

function StatCard({ label, value, accent }: { label: string; value: string; accent: string }) {
  const accentMap: Record<string, string> = {
    valve: 'text-valve', opc: 'text-opc', equipment: 'text-equipment',
  }
  return (
    <div className="rounded-lg border border-border bg-canvas px-3 py-2.5">
      <p className={`text-lg font-bold ${accentMap[accent] ?? 'text-foreground'}`}>{value}</p>
      <p className="text-[10px] text-muted">{label}</p>
    </div>
  )
}
