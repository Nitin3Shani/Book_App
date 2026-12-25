export type Problem = {
  error_code: string
  title?: string
  detail?: string
  resolution?: string
}

export class ApiError extends Error {
  status: number
  code: string
  title: string
  detail: string
  resolution?: string
  retryAfter?: number

  constructor(problem: Problem, status: number, retryAfter?: number) {
    super(problem.detail || problem.title || 'Request failed')
    this.name = 'ApiError'
    this.status = status
    this.code = problem.error_code || 'REQUEST_FAILED'
    this.title = problem.title || 'Something went wrong'
    this.detail = problem.detail || this.title
    this.resolution = problem.resolution
    this.retryAfter = retryAfter
  }
}

export function isApiError(error: unknown): error is ApiError {
  return error instanceof ApiError
}

const FALLBACKS: Record<number, { code: string; title: string; detail: string }> = {
  400: { code: 'BAD_REQUEST', title: 'That request could not be handled', detail: 'Check the details and try again.' },
  401: { code: 'SESSION_EXPIRED', title: 'Session ended', detail: 'Your session has ended. Sign in again.' },
  403: { code: 'FORBIDDEN', title: 'Not allowed', detail: 'You do not have permission to do that.' },
  404: { code: 'NOT_FOUND', title: 'Not found', detail: 'We could not find what you asked for.' },
  409: { code: 'CONFLICT', title: 'Already exists', detail: 'That already exists.' },
  422: { code: 'VALIDATION_ERROR', title: 'Some details need fixing', detail: 'Check the form and try again.' },
  429: { code: 'RATE_LIMITED', title: 'Too many attempts', detail: 'Please wait a moment before trying again.' },
}

function fallbackFor(status: number) {
  return (
    FALLBACKS[status] ??
    (status >= 500
      ? { code: 'UPSTREAM_ERROR', title: 'The book service ran into a problem', detail: 'Something went wrong on the book service. Try again in a moment.' }
      : { code: 'REQUEST_FAILED', title: 'Something went wrong', detail: 'The request could not be completed.' })
  )
}

function validationDetail(detail: unknown[]): string {
  const messages = detail
    .map((item) => {
      if (item && typeof item === 'object' && 'msg' in item && typeof item.msg === 'string') {
        return item.msg
      }
      return null
    })
    .filter((message): message is string => Boolean(message))
  return messages.length > 0 ? messages.join(' ') : 'Some fields need attention.'
}

export function toApiError(status: number, body: unknown, retryAfterHeader?: string | null): ApiError {
  const retryAfter = parseRetryAfter(retryAfterHeader)
  const fallback = fallbackFor(status)

  if (body && typeof body === 'object' && !Array.isArray(body)) {
    const record = body as Record<string, unknown>
    const rawDetail = record.detail
    const detail =
      typeof rawDetail === 'string'
        ? rawDetail
        : Array.isArray(rawDetail)
          ? validationDetail(rawDetail)
          : typeof record.title === 'string'
            ? record.title
            : fallback.detail
    const code =
      typeof record.error_code === 'string' && record.error_code.length > 0
        ? record.error_code
        : fallback.code
    const title = typeof record.title === 'string' && record.title.length > 0 ? record.title : fallback.title
    const resolution = typeof record.resolution === 'string' ? record.resolution : undefined

    return new ApiError({ error_code: code, title, detail, resolution }, status, retryAfter)
  }

  return new ApiError({ error_code: fallback.code, title: fallback.title, detail: fallback.detail }, status, retryAfter)
}

function parseRetryAfter(value?: string | null): number | undefined {
  if (!value) return undefined
  const seconds = Number(value)
  return Number.isFinite(seconds) && seconds > 0 ? seconds : undefined
}
