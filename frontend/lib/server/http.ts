import { NextResponse, type NextRequest } from 'next/server'
import type { Problem } from '@/lib/problems'
import type { BackendFail } from './backend'
import { clearAuthCookies, ensureCsrfCookie } from './cookies'

type ProblemOptions = {
  headers?: Record<string, string>
  clearAuth?: boolean
}

export function problemResponse(
  request: NextRequest,
  status: number,
  problem: Problem,
  options: ProblemOptions = {},
): NextResponse {
  const response = NextResponse.json(problem, { status, headers: options.headers })
  response.headers.set('Cache-Control', 'no-store')
  if (options.clearAuth) clearAuthCookies(response)
  ensureCsrfCookie(request, response)
  return response
}

export function backendProblemResponse(request: NextRequest, fail: BackendFail): NextResponse {
  const headers: Record<string, string> = {}
  if (fail.retryAfter) headers['Retry-After'] = fail.retryAfter
  return problemResponse(request, fail.status, fail.problem, { headers })
}

export function jsonNoStore(body: unknown, status = 200): NextResponse {
  const response = NextResponse.json(body, { status })
  response.headers.set('Cache-Control', 'no-store')
  return response
}
