import type { NextRequest } from 'next/server'
import { forwardToBackend, readJsonBody } from '@/lib/server/forward'
import { requireCsrf } from '@/lib/server/guard'
import { problemResponse } from '@/lib/server/http'
import { bookPayloadSchema, firstIssueMessage } from '@/lib/validation'

export const maxDuration = 30

export async function GET(request: NextRequest) {
  return forwardToBackend(request, '/books/', { method: 'GET' })
}

export async function POST(request: NextRequest) {
  const csrfError = requireCsrf(request)
  if (csrfError) return csrfError

  const parsedBody = await readJsonBody(request)
  if (!parsedBody.ok) {
    return problemResponse(request, 400, {
      error_code: 'INVALID_BODY',
      title: 'Invalid request',
      detail: 'Expected a JSON body.',
    })
  }

  const parsed = bookPayloadSchema.safeParse(parsedBody.body)
  if (!parsed.success) {
    return problemResponse(request, 422, {
      error_code: 'VALIDATION_ERROR',
      title: 'Check the book details',
      detail: firstIssueMessage(parsed.error),
    })
  }

  return forwardToBackend(request, '/books/', { method: 'POST', body: parsed.data })
}
