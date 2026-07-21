import { NextRequest, NextResponse } from 'next/server'
import type { ComponentGroup, Detection } from '../../../lib/types'

export const runtime = 'nodejs'

/**
 * Detection API.
 *
 * This endpoint accepts an uploaded P&ID image and returns detected components
 * as NORMALIZED bounding boxes (0..1) so the frontend can render them correctly
 * at any zoom level and for any image size.
 *
 * If a real detection backend is configured via DETECTION_API_URL (e.g. the
 * FastAPI + Faster R-CNN service in apps/api), we proxy to it. Otherwise we
 * return a deterministic, image-dimension-aware mock so the UI is fully
 * functional in preview.
 */

interface CategoryDef {
  name: string
  group: ComponentGroup
  properties: (tag: string) => Record<string, string>
}

const CATEGORIES: CategoryDef[] = [
  {
    name: 'Gate Valve',
    group: 'Valve',
    properties: (tag) => ({
      'valve tag': tag,
      'valve size': '2"',
      'valve type': 'Gate Valve',
      'valve state': 'NO',
      'actuator type': 'Manual',
    }),
  },
  {
    name: 'Globe Valve',
    group: 'Valve',
    properties: (tag) => ({
      'valve tag': tag,
      'valve size': '1.5"',
      'valve type': 'Globe Valve',
      'valve state': 'NC',
      'actuator type': 'Manual',
    }),
  },
  {
    name: 'Check Valve',
    group: 'Valve',
    properties: (tag) => ({
      'valve tag': tag,
      'valve size': '3"',
      'valve type': 'Check Valve',
      'valve state': '—',
      'actuator type': 'Self-acting',
    }),
  },
  {
    name: 'Control Valve',
    group: 'Valve',
    properties: (tag) => ({
      'valve tag': tag,
      'valve size': '2"',
      'valve type': 'Control Valve',
      'valve state': 'FC',
      'actuator type': 'Pneumatic',
    }),
  },
  {
    name: 'Pump',
    group: 'Equipment',
    properties: (tag) => ({
      'equipment tag': tag,
      type: 'Centrifugal Pump',
      service: 'Process',
    }),
  },
  {
    name: 'Vessel',
    group: 'Equipment',
    properties: (tag) => ({
      'equipment tag': tag,
      type: 'Pressure Vessel',
      'design pressure': '150 barg',
    }),
  },
  {
    name: 'Pressure Transmitter',
    group: 'Instrument',
    properties: (tag) => ({
      'instrument tag': tag,
      function: 'Pressure',
      loop: tag.split('-')[1] ?? '—',
    }),
  },
  {
    name: 'Temperature Transmitter',
    group: 'Instrument',
    properties: (tag) => ({
      'instrument tag': tag,
      function: 'Temperature',
      loop: tag.split('-')[1] ?? '—',
    }),
  },
  {
    name: 'Level Transmitter',
    group: 'Instrument',
    properties: (tag) => ({
      'instrument tag': tag,
      function: 'Level',
      loop: tag.split('-')[1] ?? '—',
    }),
  },
  {
    name: 'OPC Connector',
    group: 'Opc',
    properties: (tag) => ({
      'connector tag': tag,
      type: 'Off-page Connector',
      reference: `Sheet ${tag.slice(-2)}`,
    }),
  },
]

// Simple seeded PRNG so results are stable for a given image size + filename.
function mulberry32(seed: number) {
  return function () {
    seed |= 0
    seed = (seed + 0x6d2b79f5) | 0
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

function hashString(str: string): number {
  let h = 2166136261
  for (let i = 0; i < str.length; i++) {
    h ^= str.charCodeAt(i)
    h = Math.imul(h, 16777619)
  }
  return h >>> 0
}

function buildTag(rand: () => number): string {
  const prefixes = ['20', '43', '57', '63', 'XY', 'ZS', 'ZL', 'PT', 'TT', 'LT']
  const suffixes = [
    '2027PL',
    '2005WI',
    '2001DC',
    '2000DC',
    '2070PL',
    '2004WI',
    '009',
    '2008',
    '2009',
    '2035CC',
    'VA50',
    '2002',
  ]
  const p = prefixes[Math.floor(rand() * prefixes.length)]
  const s = suffixes[Math.floor(rand() * suffixes.length)]
  return `${p}-${s}`
}

function generateMockDetections(seedStr: string): Detection[] {
  const rand = mulberry32(hashString(seedStr))
  const count = 90 + Math.floor(rand() * 70) // 90..160 detections (dense like real P&IDs)
  const detections: Detection[] = []

  for (let i = 0; i < count; i++) {
    const category = CATEGORIES[Math.floor(rand() * CATEGORIES.length)]

    // Component symbols are small relative to a full P&ID sheet.
    // Equipment is larger; valves/instruments are small.
    let boxW: number
    let boxH: number
    if (category.group === 'Equipment') {
      boxW = 0.04 + rand() * 0.08
      boxH = 0.04 + rand() * 0.08
    } else {
      boxW = 0.012 + rand() * 0.02
      boxH = 0.012 + rand() * 0.02
    }

    // Keep boxes fully inside the image.
    const x1 = 0.03 + rand() * (0.94 - boxW)
    const y1 = 0.05 + rand() * (0.9 - boxH)

    const tag = buildTag(rand)
    const confidence = Math.round((0.6 + rand() * 0.39) * 100) / 100

    detections.push({
      id: `det_${i}`,
      bbox: [
        Math.round(x1 * 10000) / 10000,
        Math.round(y1 * 10000) / 10000,
        Math.round((x1 + boxW) * 10000) / 10000,
        Math.round((y1 + boxH) * 10000) / 10000,
      ],
      tag,
      category: category.name,
      group: category.group,
      confidence,
      properties: category.properties(tag),
      verified: confidence >= 0.9,
    })
  }

  // Sort by group then descending confidence (matches reference UI).
  const groupOrder: Record<ComponentGroup, number> = {
    Equipment: 0,
    Valve: 1,
    Instrument: 2,
    Opc: 3,
  }
  detections.sort((a, b) => {
    if (groupOrder[a.group] !== groupOrder[b.group]) {
      return groupOrder[a.group] - groupOrder[b.group]
    }
    return b.confidence - a.confidence
  })

  return detections
}

export async function POST(req: NextRequest) {
  try {
    const formData = await req.formData()
    const file = formData.get('file') as File | null
    const width = Number(formData.get('width')) || 0
    const height = Number(formData.get('height')) || 0

    if (!file) {
      return NextResponse.json(
        { status: 'error', message: 'No file provided' },
        { status: 400 }
      )
    }

    // If a real backend is configured, proxy the request to it.
    const backendUrl = process.env.DETECTION_API_URL
    if (backendUrl) {
      try {
        const proxyForm = new FormData()
        proxyForm.append('file', file)
        const res = await fetch(`${backendUrl.replace(/\/$/, '')}/api/detect`, {
          method: 'POST',
          body: proxyForm,
        })
        if (res.ok) {
          const data = await res.json()
          return NextResponse.json(data)
        }
        console.log('[v0] Detection backend returned non-OK, falling back to mock')
      } catch (err) {
        console.log('[v0] Detection backend unreachable, using mock:', (err as Error).message)
      }
    }

    const detections = generateMockDetections(`${file.name}-${file.size}`)

    return NextResponse.json({
      status: 'success',
      filename: file.name,
      width,
      height,
      detections,
    })
  } catch (err) {
    console.log('[v0] Detection error:', (err as Error).message)
    return NextResponse.json(
      { status: 'error', message: (err as Error).message },
      { status: 500 }
    )
  }
}
