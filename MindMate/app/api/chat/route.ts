import { forwardToFastAPI } from '@/lib/mindmate-api'

export const runtime = 'nodejs'
export const maxDuration = 30

export async function POST(request: Request) {
  let payload: unknown
  try {
    payload = await request.json()
  } catch {
    return Response.json({ error: 'Please send a valid JSON message payload.' }, { status: 400 })
  }

  if (!payload || typeof payload !== 'object' || !('messages' in payload) || !Array.isArray(payload.messages)) {
    return Response.json({ error: 'Please send a valid message.' }, { status: 400 })
  }

  const messages = payload.messages.slice(-10)
  const hasInvalidMessage =
    !messages.length ||
    messages.some(
      (message) =>
        !message ||
        typeof message !== 'object' ||
        !('role' in message) ||
        !('content' in message) ||
        !['user', 'assistant'].includes(String(message.role)) ||
        typeof message.content !== 'string' ||
        message.content.length > 1200,
    )

  if (hasInvalidMessage) {
    return Response.json({ error: 'Messages must be text, 1,200 characters or less.' }, { status: 400 })
  }

  const latest = messages[messages.length - 1]
  if (latest.role !== 'user' || !latest.content.trim()) {
    return Response.json({ error: 'Send a message to continue.' }, { status: 400 })
  }

  return forwardToFastAPI('/chat', {
    method: 'POST',
    body: JSON.stringify({
      messages: messages.map((message) => ({
        role: message.role,
        content: message.content,
      })),
    }),
  })
}
