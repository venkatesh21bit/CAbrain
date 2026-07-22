/**
 * GET  /api/kb/documents/[id]         → status check
 * GET  /api/kb/documents/[id]/serve   → stream original file (handled by /serve/route.ts)
 * DELETE /api/kb/documents/[id]       → Python DELETE /api/v1/documents/{id}
 */
export const runtime = 'nodejs'

const BACKEND = process.env.RAG_BACKEND_URL ?? 'http://127.0.0.1:8000'

export async function GET(
  _req: Request,
  { params }: { params: Promise<{ id: string }> }
) {
  const { id } = await params
  const res = await fetch(`${BACKEND}/api/v1/documents/${id}/status`, { cache: 'no-store' })
  const body = await res.text()
  return new Response(body, {
    status: res.status,
    headers: { 'Content-Type': 'application/json' },
  })
}

export async function DELETE(
  _req: Request,
  { params }: { params: Promise<{ id: string }> }
) {
  const { id } = await params
  const res = await fetch(`${BACKEND}/api/v1/documents/${id}`, { method: 'DELETE' })
  const body = await res.text()
  return new Response(body, {
    status: res.status,
    headers: { 'Content-Type': 'application/json' },
  })
}
