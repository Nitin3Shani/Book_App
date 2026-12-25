import { timingSafeEqual } from 'node:crypto'
import type { NextRequest, NextResponse } from 'next/server'
import { CSRF_COOKIE } from '@/lib/cookie-names'
import { problemResponse } from './http'

export function isSameOrigin(request: NextRequest): boolean {
  const origin = request.headers.get('origin')
  if (!origin) return true
  const host = request.headers.get('x-forwarded-host') ?? request.headers.get('host')
  if (!host) return false
  try {
    return new URL(origin).host === host
  } catch {
    return false
  }
}

export function hasValidCsrfToken(request: NextRequest): boolean {
  const cookie = request.cookies.get(CSRF_COOKIE)?.value
  const header = request.headers.get('x-csrf-token')
  if (!cookie || !header) return false
  const expected = Buffer.from(cookie)
  const received = Buffer.from(header)
  if (expected.length !== received.length) return false
  return timingSafeEqual(expected, received)
}

export function requireSameOrigin(request: NextRequest): NextResponse | null {
  if (isSameOrigin(request)) return null
  return problemResponse(request, 403, {
    error_code: 'ORIGIN_NOT_ALLOWED',
    title: 'Request blocked',
    detail: 'This request came from another site.',
  })
}

export function requireCsrf(request: NextRequest): NextResponse | null {
  const originError = requireSameOrigin(request)
  if (originError) return originError
  if (hasValidCsrfToken(request)) return null
  return problemResponse(request, 403, {
    error_code: 'CSRF_FAILED',
    title: 'Request blocked',
    detail: 'A valid security token is required for this action.',
    resolution: 'Reload the page and try again.',
  })
}
