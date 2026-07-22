/**
 * Proxy: GET /api/kb/documents/[id]/serve  →  Python GET /api/v1/documents/{id}/serve
 * Streams the original uploaded file (PDF, image, etc.) for in-browser viewing.
 */
export const runtime = 'nodejs'
export const maxDuration = 30

const BACKEND = process.env.RAG_BACKEND_URL ?? 'http://127.0.0.1:8000'

export async function GET(
  _req: Request,
  { params }: { params: Promise<{ id: string }> }
) {
  const { id } = await params
  const res = await fetch(`${BACKEND}/api/v1/documents/${id}/serve`, {
    cache: 'no-store',
  })

  if (!res.ok) {
    return new Response(JSON.stringify({ detail: 'File not found' }), {
      status: res.status,
      headers: { 'Content-Type': 'application/json' },
    })
  }

  // Forward the file with original Content-Type and Content-Disposition
  const contentType = res.headers.get('Content-Type') ?? 'application/octet-stream'
  const disposition = res.headers.get('Content-Disposition') ?? 'inline'

  return new Response(res.body, {
    status: 200,
    headers: {
      'Content-Type': contentType,
      'Content-Disposition': disposition,
    },
  })
}
