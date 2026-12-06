const FASTAPI_BASE_URL = (process.env.FASTAPI_BASE_URL || 'http://127.0.0.1:8000').replace(/\/+$/, '')

export type BackendHealth = {
  status: 'ok'
  service: string
  version: string
  database: 'connected' | 'error'
  llm_provider: string
  llm_model: string | null
  llm_configured: boolean
  guardrails_enabled: boolean
}

export async function forwardToFastAPI(path: string, init: RequestInit, timeoutMs = 30_000) {
  try {
    const response = await fetch(`${FASTAPI_BASE_URL}${path}`, {
      ...init,
      cache: 'no-store',
      headers: { 'Content-Type': 'application/json', ...init.headers },
      signal: AbortSignal.timeout(timeoutMs),
    })
    const contentType = response.headers.get('content-type') ?? ''
    if (!contentType.includes('application/json')) {
      return Response.json({ error: 'The FastAPI service returned an unexpected response.' }, { status: 502 })
    }
    return new Response(await response.text(), {
      status: response.status,
      headers: { 'Content-Type': 'application/json; charset=utf-8' },
    })
  } catch {
    return Response.json(
      { error: 'Python FastAPI service is unavailable. Start the backend and set FASTAPI_BASE_URL if needed.' },
      { status: 503 },
    )
  }
}

export async function fetchJson<T>(url: string): Promise<T> {
  const response = await fetch(url, { cache: 'no-store' })
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    throw new Error(data?.error || data?.detail || 'Could not load this information.')
  }
  return data as T
}
