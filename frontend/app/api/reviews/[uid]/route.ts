import type { NextRequest } from 'next/server'
import { forwardToBackend, readJsonBody } from '@/lib/server/forward'
import { requireCsrf } from '@/lib/server/guard'
import { problemResponse } from '@/lib/server/http'
import { firstIssueMessage, isUuid, reviewUpdateSchema } from '@/lib/validation'

export const maxDuration = 30

type RouteContext = { params: Promise<{ uid: string }> }

function reviewNotFound(request: NextRequest) {
  return problemResponse(request, 404, {
    error_code: 'REVIEW_NOT_FOUND',
    title: 'Review not found',
    detail: "We couldn't find that review.",
  })
}

export async function PATCH(request: NextRequest, context: RouteContext) {
  const csrfError = requireCsrf(request)
  if (csrfError) return csrfError

  const { uid } = await context.params
  if (!isUuid(uid)) return reviewNotFound(request)

  const parsedBody = await readJsonBody(request)
  if (!parsedBody.ok) {
    return problemResponse(request, 400, {
      error_code: 'INVALID_BODY',
      title: 'Invalid request',
      detail: 'Expected a JSON body.',
    })
  }

  const parsed = reviewUpdateSchema.safeParse(parsedBody.body)
  if (!parsed.success) {
    return problemResponse(request, 422, {
      error_code: 'VALIDATION_ERROR',
      title: 'Check your review',
      detail: firstIssueMessage(parsed.error),
    })
  }

  return forwardToBackend(request, `/reviews/${uid}`, { method: 'PATCH', body: parsed.data })
}

export async function DELETE(request: NextRequest, context: RouteContext) {
  const { uid } = await context.params
  if (!isUuid(uid)) return reviewNotFound(request)
  return forwardToBackend(request, `/reviews/${uid}`, { method: 'DELETE' })
}
