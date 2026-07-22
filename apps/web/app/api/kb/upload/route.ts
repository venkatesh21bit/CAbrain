/**
 * Proxy: POST /api/kb/upload  →  Python RAG backend POST /api/v1/documents/upload
 * Streams the multipart body straight through — no buffering.
 */
export const runtime = 'nodejs'
export const maxDuration = 60

const BACKEND = process.env.RAG_BACKEND_URL ?? 'http://127.0.0.1:8000'

export async function POST(req: Request) {
  const formData = await req.formData()

  const res = await fetch(`${BACKEND}/api/v1/documents/upload`, {
    method: 'POST',
    body: formData,
  })

  const body = await res.text()
  return new Response(body, {
    status: res.status,
    headers: { 'Content-Type': 'application/json' },
  })
}
