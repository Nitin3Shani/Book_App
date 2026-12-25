import type { NextRequest } from 'next/server'
import { callBackend } from '@/lib/server/backend'
import { ACCESS_COOKIE, clearAuthCookies, clearCsrfCookie } from '@/lib/server/cookies'
import { requireCsrf } from '@/lib/server/guard'
import { jsonNoStore } from '@/lib/server/http'

export const maxDuration = 30

export async function POST(request: NextRequest) {
  const csrfError = requireCsrf(request)
  if (csrfError) return csrfError

  const accessToken = request.cookies.get(ACCESS_COOKIE)?.value
  if (accessToken) {
    // Best effort: clear the browser session even if the upstream call fails.
    await callBackend('/users/logout', { method: 'POST', accessToken })
  }

  const response = jsonNoStore({ ok: true })
  clearAuthCookies(response)
  clearCsrfCookie(response)
  return response
}
