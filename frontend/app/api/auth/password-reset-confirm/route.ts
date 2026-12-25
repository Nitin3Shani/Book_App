import type { NextRequest } from 'next/server'
import { callBackend } from '@/lib/server/backend'
import { readJsonBody } from '@/lib/server/forward'
import { requireSameOrigin } from '@/lib/server/guard'
import { backendProblemResponse, jsonNoStore, problemResponse } from '@/lib/server/http'
import { firstIssueMessage, passwordResetConfirmSchema } from '@/lib/validation'

export const maxDuration = 30

type ResetConfirmPayload = {
  token: string
  new_password: string
  confirm_new_password: string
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

  const body = parsedBody.body
  const token = body && typeof body === 'object' && 'token' in body ? (body as { token?: unknown }).token : undefined
  if (typeof token !== 'string' || token.length === 0 || token.length > 2048) {
    return problemResponse(request, 400, {
      error_code: 'INVALID_TOKEN',
      title: 'Reset link is invalid',
      detail: 'This password reset link is invalid or incomplete.',
      resolution: 'Request a new reset link and try again.',
    })
  }

  const parsed = passwordResetConfirmSchema.safeParse(body)
  if (!parsed.success) {
    return problemResponse(request, 422, {
      error_code: 'VALIDATION_ERROR',
      title: 'Check your details',
      detail: firstIssueMessage(parsed.error),
    })
  }

  const payload: ResetConfirmPayload = {
    token,
    new_password: parsed.data.new_password,
    confirm_new_password: parsed.data.confirm_new_password,
  }

  const result = await callBackend<{ message: string }>(
    `/users/password-reset-confirm/${encodeURIComponent(token)}`,
    { method: 'POST', body: { new_password: payload.new_password, confirm_new_password: payload.confirm_new_password } },
  )
  if (!result.ok) return backendProblemResponse(request, result)

  return jsonNoStore(result.data)
}
