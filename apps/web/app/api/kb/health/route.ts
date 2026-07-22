/**
 * Proxy: GET /api/kb/health  →  Python GET /health
 * Used by the UI to show whether the RAG backend is reachable.
 */
export const runtime = 'nodejs'

const BACKEND = process.env.RAG_BACKEND_URL ?? 'http://127.0.0.1:8000'

export async function GET() {
  try {
    const res = await fetch(`${BACKEND}/health`, {
      cache: 'no-store',
      signal: AbortSignal.timeout(3000),
    })
    const body = await res.text()
    return new Response(body, {
      status: res.status,
      headers: { 'Content-Type': 'application/json' },
    })
  } catch {
    return new Response(JSON.stringify({ status: 'unreachable' }), {
      status: 503,
      headers: { 'Content-Type': 'application/json' },
    })
  }
}
