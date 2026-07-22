/**
 * Proxy: POST /api/kb/maintenance  →  Python POST /api/v1/rca/maintenance-schedule
 * Predictive maintenance schedule generation.
 */
export const runtime = 'nodejs'
export const maxDuration = 90

const BACKEND = process.env.RAG_BACKEND_URL ?? 'http://127.0.0.1:8000'

export async function POST(req: Request) {
  const body = await req.json()
  const res = await fetch(`${BACKEND}/api/v1/rca/maintenance-schedule`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  const text = await res.text()
  return new Response(text, {
    status: res.status,
    headers: { 'Content-Type': 'application/json' },
  })
}
