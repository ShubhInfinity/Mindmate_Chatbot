import { forwardToFastAPI } from '@/lib/mindmate-api'

export const runtime = 'nodejs'

export async function GET() {
  return forwardToFastAPI('/stats', { method: 'GET' })
}
