import { NextResponse, type NextRequest } from 'next/server'
import { callBackend } from './backend'
import { ACCESS_COOKIE } from './cookies'
import { requireCsrf } from './guard'
import { backendProblemResponse, jsonNoStore, problemResponse } from './http'

type ForwardOptions = {
  method: string
  body?: unknown
}

export async function forwardToBackend(
  request: NextRequest,
  path: string,
  options: ForwardOptions,
): Promise<NextResponse> {
  const method = options.method.toUpperCase()
  const isMutation = method !== 'GET' && method !== 'HEAD'

  if (isMutation) {
    const csrfError = requireCsrf(request)
    if (csrfError) return csrfError
  }

  const accessToken = request.cookies.get(ACCESS_COOKIE)?.value
  if (!accessToken) {
    return problemResponse(request, 401, {
      error_code: 'SESSION_EXPIRED',
      title: 'Not signed in',
      detail: 'Sign in to continue.',
    })
  }

  const result = await callBackend(path, { method, accessToken, body: options.body })
  if (!result.ok) return backendProblemResponse(request, result)
  if (result.status === 204) {
    return new NextResponse(null, { status: 204, headers: { 'Cache-Control': 'no-store' } })
  }
  return jsonNoStore(result.data, result.status)
}

export async function readJsonBody(request: NextRequest): Promise<{ ok: true; body: unknown } | { ok: false }> {
  try {
    return { ok: true, body: await request.json() }
  } catch {
    return { ok: false }
  }
}
