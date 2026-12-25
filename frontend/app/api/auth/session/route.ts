import type { NextRequest } from 'next/server'
import type { User } from '@/lib/types'
import { callBackend } from '@/lib/server/backend'
import { ACCESS_COOKIE, ensureCsrfCookie } from '@/lib/server/cookies'
import { backendProblemResponse, jsonNoStore, problemResponse } from '@/lib/server/http'

export const maxDuration = 30

export async function GET(request: NextRequest) {
  const accessToken = request.cookies.get(ACCESS_COOKIE)?.value
  if (!accessToken) {
    return problemResponse(request, 401, {
      error_code: 'SESSION_EXPIRED',
      title: 'Not signed in',
      detail: 'Sign in to continue.',
    })
  }

  const result = await callBackend<User>('/users/me', { accessToken })
  if (!result.ok) return backendProblemResponse(request, result)

  const response = jsonNoStore({ user: result.data })
  ensureCsrfCookie(request, response)
  return response
}
