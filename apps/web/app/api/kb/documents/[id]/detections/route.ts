import { NextRequest } from 'next/server'

export const runtime = 'nodejs'

const BACKEND = process.env.RAG_BACKEND_URL ?? 'http://127.0.0.1:8000'

export async function GET(
  _req: NextRequest,
  { params }: { params: Promise<{ id: string }> }
) {
  const { id } = await params
  try {
    const res = await fetch(`${BACKEND}/api/v1/documents/${id}/detections`, { cache: 'no-store' })
    const body = await res.text()
    return new Response(body, {
      status: res.status,
      headers: { 'Content-Type': 'application/json' },
    })
  } catch (err) {
    return new Response(JSON.stringify({ detections: [] }), {
      status: 500,
      headers: { 'Content-Type': 'application/json' },
    })
  }
}
