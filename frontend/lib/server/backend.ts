import { toApiError, type Problem } from '@/lib/problems'

const TIMEOUT_MS = 25_000

export type BackendFail = {
  ok: false
  status: number
  problem: Problem
  retryAfter?: string | null
}

export type BackendResult<T> =
  | { ok: true; status: number; data: T }
  | BackendFail

type CallOptions = {
  method?: string
  accessToken?: string
  refreshToken?: string
  body?: unknown
}

function upstreamProblem(): Problem {
  return {
    error_code: 'UPSTREAM_UNAVAILABLE',
    title: 'The book service is unavailable',
    detail: "We couldn't reach the book service. It is usually waking up — try again in a moment.",
    resolution: 'Wait a few seconds and try again.',
  }
}

function upstreamFail(): BackendFail {
  return { ok: false, status: 503, problem: upstreamProblem() }
}

function backendEndpoint(path: string): string | null {
  const base = process.env.BACKEND_URL?.trim().replace(/\/+$/, '')
  if (!base) return null
  return `${base}/api/v1${path.startsWith('/') ? path : `/${path}`}`
}

export async function callBackend<T = unknown>(path: string, options: CallOptions = {}): Promise<BackendResult<T>> {
  const url = backendEndpoint(path)
  if (!url) {
    return {
      ok: false,
      status: 500,
      problem: {
        error_code: 'BACKEND_URL_MISSING',
        title: 'The app is not connected to the book service',
        detail: 'BACKEND_URL is not set for this deployment.',
        resolution: 'Set BACKEND_URL to the FastAPI service origin (see .env.example) and redeploy.',
      },
    }
  }

  const headers: Record<string, string> = { accept: 'application/json' }
  if (options.body !== undefined) headers['content-type'] = 'application/json'
  const token = options.refreshToken ?? options.accessToken
  if (token) headers.authorization = `Bearer ${token}`

  let response: Response
  try {
    response = await fetch(url, {
      method: options.method ?? 'GET',
      headers,
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
      cache: 'no-store',
      signal: AbortSignal.timeout(TIMEOUT_MS),
    })
  } catch {
    return upstreamFail()
  }

  if (response.status === 204) {
    return { ok: true, status: 204, data: undefined as T }
  }

  let parsed: unknown
  try {
    const raw = await response.text()
    parsed = raw ? JSON.parse(raw) : undefined
  } catch {
    if (response.ok) return { ok: false, status: 502, problem: upstreamProblem() }
    parsed = undefined
  }

  if (response.ok) {
    return { ok: true, status: response.status, data: parsed as T }
  }

  if (response.status >= 500) {
    return upstreamFail()
  }

  const error = toApiError(response.status, parsed, response.headers.get('retry-after'))
  return {
    ok: false,
    status: response.status,
    problem: {
      error_code: error.code,
      title: error.title,
      detail: error.detail,
      resolution: error.resolution,
    },
    retryAfter: response.headers.get('retry-after'),
  }
}
