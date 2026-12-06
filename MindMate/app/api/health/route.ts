import { forwardToFastAPI } from '@/lib/mindmate-api'

export const runtime = 'nodejs'

export async function GET() {
  return forwardToFastAPI('/health', { method: 'GET' }, 3_000)
}
