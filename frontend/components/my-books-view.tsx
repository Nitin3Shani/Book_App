'use client'

import { useState } from 'react'
import Link from 'next/link'
import { Pencil, Plus, Trash2 } from 'lucide-react'
import { toast } from 'sonner'
import { BookCard } from '@/components/book-card'
import { ConfirmDialog } from '@/components/confirm-dialog'
import { EmptyState, ErrorState, PageHeader } from '@/components/states'
import { Button, buttonVariants } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { apiFetch } from '@/lib/api-client'
import { pluralize } from '@/lib/format'
import {
  BOOKS_KEY,
  MY_BOOKS_KEY,
  REVIEWS_KEY,
  SESSION_KEY,
  bookKey,
  useAllReviews,
  useMyBooks,
  useRevalidate,
} from '@/lib/hooks/use-reader'
import { ApiError } from '@/lib/problems'
import { summarizeByBook } from '@/lib/ratings'
import type { Book } from '@/lib/types'
import { cn } from '@/lib/utils'

export function MyBooksView() {
  const books = useMyBooks()
  const reviews = useAllReviews()
  const revalidate = useRevalidate()
  const [deleting, setDeleting] = useState<Book | null>(null)
  const [removing, setRemoving] = useState(false)

  const bookList = books.data ?? []
  const summaries = summarizeByBook(reviews.data ?? [])
  const loading = books.isLoading && !books.data

  async function removeBook() {
    if (!deleting) return
    setRemoving(true)
    try {
      await apiFetch<void>(bookKey(deleting.uid), { method: 'DELETE' })
      await revalidate([
        MY_BOOKS_KEY,
        BOOKS_KEY,
        REVIEWS_KEY,
        SESSION_KEY,
        bookKey(deleting.uid),
        `/api/reviews/book/${deleting.uid}`,
      ])
      toast.success(`${deleting.title} was removed from the library.`)
      setDeleting(null)
    } catch (problem) {
      toast.error(problem instanceof ApiError ? problem.detail : 'Could not delete the book.')
    } finally {
      setRemoving(false)
    }
  }

  return (
    <>
      <PageHeader
        eyebrow="Your shelf"
        title="My books"
        description={
          loading
            ? 'The books you added to the library.'
            : bookList.length === 0
              ? 'You have not added a book yet.'
              : `${pluralize(bookList.length, 'book')} you added to the library.`
        }
        actions={
          <Link href="/books/new" className={cn(buttonVariants({ size: 'lg' }), 'h-10 px-4')}>
            <Plus aria-hidden="true" />
            Add a book
          </Link>
        }
      />

      {loading ? (
        <div className="grid grid-cols-2 gap-x-5 gap-y-9 sm:grid-cols-3 lg:grid-cols-4">
          {Array.from({ length: 4 }).map((_, index) => (
            <div key={index} className="flex flex-col gap-3">
              <Skeleton className="aspect-[2/3] w-full rounded-[3px]" />
              <Skeleton className="h-5 w-4/5" />
              <Skeleton className="h-4 w-2/5" />
            </div>
          ))}
        </div>
      ) : books.error && !books.data ? (
        <ErrorState error={books.error} onRetry={() => books.mutate()} />
      ) : bookList.length === 0 ? (
        <EmptyState
          title="Nothing of yours on the shelves yet."
          action={
            <Link href="/books/new" className={cn(buttonVariants({ size: 'lg' }), 'h-10 px-4')}>
              <Plus aria-hidden="true" />
              Add your first book
            </Link>
          }
        >
          Books you add appear here so you can edit their details or take them off the shelves.
        </EmptyState>
      ) : (
        <div className="grid grid-cols-2 gap-x-5 gap-y-9 sm:grid-cols-3 lg:grid-cols-4">
          {bookList.map((book) => (
            <div key={book.uid} className="flex flex-col gap-3">
              <BookCard book={book} summary={summaries.get(book.uid)} owned />
              <div className="flex items-center justify-between gap-2 border-t border-border pt-2.5">
                <Link
                  href={`/books/${book.uid}/edit`}
                  className={cn(buttonVariants({ variant: 'outline', size: 'sm' }), 'h-8 px-2.5')}
                >
                  <Pencil aria-hidden="true" />
                  Edit
                </Link>
                <Button
                  variant="ghost"
                  size="sm"
                  className="h-8 px-2.5 text-destructive hover:bg-destructive/10 hover:text-destructive"
                  onClick={() => setDeleting(book)}
                >
                  <Trash2 aria-hidden="true" />
                  Delete
                </Button>
              </div>
            </div>
          ))}
        </div>
      )}

      <ConfirmDialog
        open={Boolean(deleting)}
        onOpenChange={(open) => {
          if (!open && !removing) setDeleting(null)
        }}
        title={deleting ? `Delete “${deleting.title}”?` : 'Delete book?'}
        description="The book leaves the library together with its reviews. This cannot be undone."
        confirmLabel="Delete book"
        pendingLabel="Deleting…"
        pending={removing}
        onConfirm={removeBook}
      />
    </>
  )
}
