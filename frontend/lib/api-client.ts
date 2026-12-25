import { CSRF_COOKIE } from '@/lib/cookie-names'
import { ApiError, toApiError } from '@/lib/problems'

export type ApiRequestOptions = {
  method?: string
  body?: unknown
  signal?: AbortSignal
}

const NO_REFRESH_PREFIXES = [
  '/api/auth/login',
  '/api/auth/signup',
  '/api/auth/logout',
  '/api/auth/refresh',
  '/api/auth/password-reset-request',
  '/api/auth/password-reset-confirm',
]

export function readCookie(name: string): string | null {
  if (typeof document === 'undefined') return null
  const prefix = `${name}=`
  const match = document.cookie.split('; ').find((row) => row.startsWith(prefix))
  return match ? decodeURIComponent(match.slice(prefix.length)) : null
}

function redirectToLogin() {
  if (typeof window === 'undefined') return
  const { pathname } = window.location
  if (pathname === '/login' || pathname === '/signup') return
  window.location.assign('/login?expired=1')
}

async function errorFromResponse(response: Response): Promise<ApiError> {
  let body: unknown = null
  try {
    body = await response.json()
  } catch {
    body = null
  }
  return toApiError(response.status, body, response.headers.get('retry-after'))
}

async function performRefresh(): Promise<void> {
  const csrf = readCookie(CSRF_COOKIE)
  const response = await fetch('/api/auth/refresh', {
    method: 'POST',
    headers: csrf ? { 'x-csrf-token': csrf } : undefined,
    credentials: 'same-origin',
    cache: 'no-store',
  })
  if (response.ok) return
  if (response.status === 401) {
    redirectToLogin()
    throw new ApiError(
      { error_code: 'SESSION_EXPIRED', title: 'Session ended', detail: 'Your session has ended. Sign in again.' },
      401,
    )
  }
  throw await errorFromResponse(response)
}

let refreshInFlight: Promise<void> | null = null

// One refresh per tab at a time, and Web Locks serialize refreshes across tabs
// so the single-use refresh token is never replayed concurrently by this browser.
export function refreshSession(): Promise<void> {
  if (refreshInFlight) return refreshInFlight
  const run = async () => {
    if (typeof navigator !== 'undefined' && 'locks' in navigator) {
      await navigator.locks.request('bookly-session-refresh', async () => {
        await performRefresh()
      })
      return
    }
    await performRefresh()
  }
  refreshInFlight = run().finally(() => {
    refreshInFlight = null
  })
  return refreshInFlight
}

async function send(path: string, options: ApiRequestOptions): Promise<Response> {
  const method = (options.method ?? 'GET').toUpperCase()
  const headers = new Headers()
  const hasBody = options.body !== undefined
  if (hasBody) headers.set('content-type', 'application/json')
  if (!['GET', 'HEAD', 'OPTIONS'].includes(method)) {
    const csrf = readCookie(CSRF_COOKIE)
    if (csrf) headers.set('x-csrf-token', csrf)
  }
  return fetch(path, {
    method,
    headers,
    body: hasBody ? JSON.stringify(options.body) : undefined,
    credentials: 'same-origin',
    cache: 'no-store',
    signal: options.signal,
  })
}

export async function apiFetch<T = unknown>(path: string, options: ApiRequestOptions = {}): Promise<T> {
  let response = await send(path, options)
  const canRefresh = !NO_REFRESH_PREFIXES.some((prefix) => path.startsWith(prefix))

  if (response.status === 401 && canRefresh) {
    await refreshSession()
    response = await send(path, options)
    if (response.status === 401) {
      redirectToLogin()
      throw new ApiError(
        { error_code: 'SESSION_EXPIRED', title: 'Session ended', detail: 'Your session has ended. Sign in again.' },
        401,
      )
    }
  }

  if (!response.ok) throw await errorFromResponse(response)
  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}
