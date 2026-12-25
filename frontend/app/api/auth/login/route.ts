import { NextResponse, type NextRequest } from 'next/server'
import { callBackend } from '@/lib/server/backend'
import { ensureCsrfCookie, setAuthCookies } from '@/lib/server/cookies'
import { readJsonBody } from '@/lib/server/forward'
import { requireSameOrigin } from '@/lib/server/guard'
import { backendProblemResponse, problemResponse } from '@/lib/server/http'
import { firstIssueMessage, loginPayloadSchema } from '@/lib/validation'

export const maxDuration = 30

type LoginResponse = {
  access_token?: string
  refresh_token?: string
  user?: { uid: string; email: string }
}

export async function POST(request: NextRequest) {
  const originError = requireSameOrigin(request)
  if (originError) return originError

  const parsedBody = await readJsonBody(request)
  if (!parsedBody.ok) {
    return problemResponse(request, 400, {
      error_code: 'INVALID_BODY',
      title: 'Invalid request',
      detail: 'Expected a JSON body.',
    })
  }

  const parsed = loginPayloadSchema.safeParse(parsedBody.body)
  if (!parsed.success) {
    return problemResponse(request, 422, {
      error_code: 'VALIDATION_ERROR',
      title: 'Check your details',
      detail: firstIssueMessage(parsed.error),
    })
  }

  const result = await callBackend<LoginResponse>('/users/login', { method: 'POST', body: parsed.data })
  if (!result.ok) return backendProblemResponse(request, result)

  const { access_token: access, refresh_token: refresh, user } = result.data ?? {}
  if (!access || !refresh || !user) {
    return problemResponse(request, 502, {
      error_code: 'UPSTREAM_ERROR',
      title: 'Unexpected response',
      detail: 'The book service did not return a session.',
      resolution: 'Try again in a moment.',
    })
  }

  const response = NextResponse.json({ user }, { status: 200 })
  response.headers.set('Cache-Control', 'no-store')
  setAuthCookies(response, { access, refresh })
  ensureCsrfCookie(request, response)
  return response
}
