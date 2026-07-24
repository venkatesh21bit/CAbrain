import { NextResponse } from 'next/server'

const BACKEND = process.env.NEXT_PUBLIC_API_URL ?? 'http://127.0.0.1:8000'

export async function GET() {
  try {
    const res = await fetch(`${BACKEND}/api/v1/chat/suggestions`, { cache: 'no-store' })
    const data = await res.json()
    return NextResponse.json(data)
  } catch (error) {
    return NextResponse.json(
      { suggestions: ["What plant safety procedures are currently in place?", "Show compliance status for instruments"] },
      { status: 500 }
    )
  }
}
