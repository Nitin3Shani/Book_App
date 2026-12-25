import type { NextRequest } from 'next/server'
import { forwardToBackend } from '@/lib/server/forward'

export const maxDuration = 30

export async function GET(request: NextRequest) {
  return forwardToBackend(request, '/books/my-books', { method: 'GET' })
}
