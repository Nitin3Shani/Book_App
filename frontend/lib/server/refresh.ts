import type { Problem } from '@/lib/problems'
import { callBackend } from './backend'

export type RefreshResult =
  | { ok: true; access: string; refresh: string }
  | { ok: false; kind: 'rejected' }
  | { ok: false; kind: 'unavailable'; problem: Problem }

type RefreshTokensResponse = {
  access_token?: unknown
  refresh_token?: unknown
}

async function runRefresh(refreshToken: string): Promise<RefreshResult> {
  try {
    const result = await callBackend<RefreshTokensResponse>('/users/refresh_token', { refreshToken })
    if (result.ok) {
      const { access_token: access, refresh_token: refresh } = result.data ?? {}
      if (typeof access === 'string' && typeof refresh === 'string') {
        return { ok: true, access, refresh }
      }
      return { ok: false, kind: 'rejected' }
    }
    if (result.status < 500) {
      return { ok: false, kind: 'rejected' }
    }
    return { ok: false, kind: 'unavailable', problem: result.problem }
  } catch {
    return {
      ok: false,
      kind: 'unavailable',
      problem: {
        error_code: 'UPSTREAM_UNAVAILABLE',
        title: 'The book service is unavailable',
        detail: "We couldn't reach the book service. Try again in a moment.",
        resolution: 'Wait a few seconds and try again.',
      },
    }
  }
}

// Refresh tokens are single-use upstream. Within one server instance, concurrent
// requests carrying the same refresh token share a single rotation; otherwise the
// second request would replay a consumed token and end the session.
let inFlight: { key: string; promise: Promise<RefreshResult> } | null = null

export function refreshTokens(refreshToken: string): Promise<RefreshResult> {
  if (inFlight?.key === refreshToken) return inFlight.promise
  const promise = runRefresh(refreshToken).finally(() => {
    if (inFlight?.promise === promise) inFlight = null
  })
  inFlight = { key: refreshToken, promise }
  return promise
}
