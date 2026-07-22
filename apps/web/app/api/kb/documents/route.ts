/**
 * Proxy: GET /api/kb/documents  →  Python GET /api/v1/documents/
 */
export const runtime = 'nodejs'

const BACKEND = process.env.RAG_BACKEND_URL ?? 'http://127.0.0.1:8000'

export async function GET() {
  const res = await fetch(`${BACKEND}/api/v1/documents/`, { cache: 'no-store' })
  const body = await res.text()
  return new Response(body, {
    status: res.status,
    headers: { 'Content-Type': 'application/json' },
  })
}
