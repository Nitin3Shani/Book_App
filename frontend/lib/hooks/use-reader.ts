'use client'

import { useCallback } from 'react'
import useSWR, { useSWRConfig } from 'swr'
import type { ApiError } from '@/lib/problems'
import type { Book, Review, User } from '@/lib/types'

export const SESSION_KEY = '/api/auth/session'
export const BOOKS_KEY = '/api/books'
export const MY_BOOKS_KEY = '/api/books/mine'
export const REVIEWS_KEY = '/api/reviews'
export const bookKey = (uid: string) => `/api/books/${uid}`
export const bookReviewsKey = (uid: string) => `/api/reviews/book/${uid}`

export function useSession() {
  const { data, error, isLoading, mutate } = useSWR<{ user: User }>(SESSION_KEY)
  return { user: data?.user ?? null, error: error as ApiError | undefined, isLoading, mutate }
}

export function useBooks() {
  return useSWR<Book[]>(BOOKS_KEY)
}

export function useMyBooks() {
  return useSWR<Book[]>(MY_BOOKS_KEY)
}

export function useBook(uid: string) {
  return useSWR<Book>(bookKey(uid))
}

export function useAllReviews() {
  return useSWR<Review[]>(REVIEWS_KEY)
}

export function useBookReviews(uid: string) {
  return useSWR<Review[]>(bookReviewsKey(uid))
}

export function useRevalidate() {
  const { mutate } = useSWRConfig()
  return useCallback(
    async (keys: string[]) => {
      await Promise.all(keys.map((key) => mutate(key)))
    },
    [mutate],
  )
}
