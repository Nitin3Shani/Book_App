import { randomBytes } from 'node:crypto'
import type { NextRequest, NextResponse } from 'next/server'
import { ACCESS_COOKIE, CSRF_COOKIE, REFRESH_COOKIE } from '@/lib/cookie-names'

export { ACCESS_COOKIE, CSRF_COOKIE, REFRESH_COOKIE }

export const ACCESS_MAX_AGE = 30 * 60
export const REFRESH_MAX_AGE = 7 * 24 * 60 * 60

const cookieBase = {
  path: '/',
  sameSite: 'lax' as const,
  secure: process.env.NODE_ENV === 'production',
}

export function setAuthCookies(response: NextResponse, tokens: { access: string; refresh: string }) {
  response.cookies.set(ACCESS_COOKIE, tokens.access, {
    ...cookieBase,
    httpOnly: true,
    maxAge: ACCESS_MAX_AGE,
  })
  response.cookies.set(REFRESH_COOKIE, tokens.refresh, {
    ...cookieBase,
    httpOnly: true,
    maxAge: REFRESH_MAX_AGE,
  })
}

export function clearAuthCookies(response: NextResponse) {
  response.cookies.set(ACCESS_COOKIE, '', { ...cookieBase, httpOnly: true, maxAge: 0 })
  response.cookies.set(REFRESH_COOKIE, '', { ...cookieBase, httpOnly: true, maxAge: 0 })
}

export function clearCsrfCookie(response: NextResponse) {
  response.cookies.set(CSRF_COOKIE, '', { ...cookieBase, httpOnly: false, maxAge: 0 })
}

export function ensureCsrfCookie(request: NextRequest, response: NextResponse) {
  if (request.cookies.get(CSRF_COOKIE)?.value) return
  response.cookies.set(CSRF_COOKIE, randomBytes(32).toString('base64url'), {
    ...cookieBase,
    httpOnly: false,
    maxAge: REFRESH_MAX_AGE,
  })
}
