import type { NextRequest } from 'next/server'
import { callBackend } from '@/lib/server/backend'
import { readJsonBody } from '@/lib/server/forward'
import { requireSameOrigin } from '@/lib/server/guard'
import { backendProblemResponse, jsonNoStore, problemResponse } from '@/lib/server/http'
import { firstIssueMessage, passwordResetRequestSchema } from '@/lib/validation'

export const maxDuration = 30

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

  const parsed = passwordResetRequestSchema.safeParse(parsedBody.body)
  if (!parsed.success) {
    return problemResponse(request, 422, {
      error_code: 'VALIDATION_ERROR',
      title: 'Check your details',
      detail: firstIssueMessage(parsed.error),
    })
  }

  const result = await callBackend<{ message: string }>('/users/password-reset-request', {
    method: 'POST',
    body: parsed.data,
  })
  if (!result.ok) return backendProblemResponse(request, result)

  return jsonNoStore(result.data)
}
