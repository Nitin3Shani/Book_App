import type { NextRequest } from 'next/server'
import { REFRESH_COOKIE, ensureCsrfCookie, setAuthCookies } from '@/lib/server/cookies'
import { requireCsrf } from '@/lib/server/guard'
import { jsonNoStore, problemResponse } from '@/lib/server/http'
import { refreshTokens } from '@/lib/server/refresh'

export const maxDuration = 30

export async function POST(request: NextRequest) {
  const csrfError = requireCsrf(request)
  if (csrfError) return csrfError

  const refreshToken = request.cookies.get(REFRESH_COOKIE)?.value
  if (!refreshToken) {
    return problemResponse(
      request,
      401,
      { error_code: 'SESSION_EXPIRED', title: 'Session ended', detail: 'There is no active session.' },
      { clearAuth: true },
    )
  }

  const result = await refreshTokens(refreshToken)

  if (result.ok) {
    const response = jsonNoStore({ ok: true })
    setAuthCookies(response, { access: result.access, refresh: result.refresh })
    ensureCsrfCookie(request, response)
    return response
  }

  if (result.kind === 'rejected') {
    return problemResponse(
      request,
      401,
      {
        error_code: 'SESSION_EXPIRED',
        title: 'Session ended',
        detail: 'Your session has ended. Sign in again.',
      },
      { clearAuth: true },
    )
  }

  // Upstream is unavailable: keep the refresh cookie so the session can recover.
  return problemResponse(request, 503, result.problem)
}
