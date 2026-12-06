import { forwardToFastAPI } from '@/lib/mindmate-api'

export const runtime = 'nodejs'

const allowedMoods = new Set(['happy', 'calm', 'neutral', 'anxious', 'sad', 'stressed'])
const datePattern = /^\d{4}-\d{2}-\d{2}$/

function isValidDate(value: unknown): value is string {
  if (typeof value !== 'string' || !datePattern.test(value)) return false
  const date = new Date(`${value}T12:00:00.000Z`)
  return !Number.isNaN(date.getTime()) && date.toISOString().slice(0, 10) === value
}

export async function GET(request: Request) {
  const params = new URL(request.url).searchParams
  const from = params.get('from')
  const to = params.get('to')
  if (!isValidDate(from) || !isValidDate(to) || from > to) {
    return Response.json({ error: 'Provide a valid mood history date range.' }, { status: 400 })
  }

  return forwardToFastAPI(`/moods?from=${encodeURIComponent(from)}&to=${encodeURIComponent(to)}`, { method: 'GET' })
}

export async function POST(request: Request) {
  let payload: unknown
  try {
    payload = await request.json()
  } catch {
    return Response.json({ error: 'Send a valid JSON mood check-in.' }, { status: 400 })
  }

  if (typeof payload !== 'object' || payload === null) {
    return Response.json({ error: 'Choose a valid mood and date.' }, { status: 400 })
  }

  const moodPayload = payload as Record<string, unknown>
  if (!allowedMoods.has(String(moodPayload.mood)) || !isValidDate(moodPayload.date) || ('note' in moodPayload && (typeof moodPayload.note !== 'string' || moodPayload.note.length > 500))) {
    return Response.json({ error: 'Choose a valid mood and date. Notes must be 500 characters or less.' }, { status: 400 })
  }

  return forwardToFastAPI('/moods', {
    method: 'POST',
    body: JSON.stringify({ mood: moodPayload.mood, date: moodPayload.date, note: typeof moodPayload.note === 'string' ? moodPayload.note.trim() : '' }),
  })
}
