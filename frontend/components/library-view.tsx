'use client'

import Link from 'next/link'
import { Plus } from 'lucide-react'
import { BookCard } from '@/components/book-card'
import { EmptyState, ErrorState, PageHeader } from '@/components/states'
import { buttonVariants } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { pluralize } from '@/lib/format'
import { useAllReviews, useBooks, useSession } from '@/lib/hooks/use-reader'
import { summarizeByBook } from '@/lib/ratings'
import { cn } from '@/lib/utils'

function LibrarySkeleton() {
  return (
    <div className="grid grid-cols-2 gap-x-5 gap-y-9 sm:grid-cols-3 lg:grid-cols-4">
      {Array.from({ length: 8 }).map((_, index) => (
        <div key={index} className="flex flex-col gap-3">
          <Skeleton className="aspect-[2/3] w-full rounded-[3px]" />
          <Skeleton className="h-5 w-4/5" />
          <Skeleton className="h-4 w-2/5" />
          <Skeleton className="h-4 w-3/5" />
        </div>
      ))}
    </div>
  )
}

export function LibraryView() {
  const { user } = useSession()
  const books = useBooks()
  const reviews = useAllReviews()

  const initialLoading = (books.isLoading && !books.data) || (reviews.isLoading && !reviews.data)
  const failed = books.error ?? reviews.error
  const bookList = books.data ?? []
  const summaries = summarizeByBook(reviews.data ?? [])

  const description = initialLoading
    ? 'Every book on the shelves.'
    : bookList.length === 0
      ? 'The shelves are waiting for their first book.'
      : `${pluralize(bookList.length, 'book')} on the shelves, rated and reviewed by readers.`

  return (
    <>
      <PageHeader
        eyebrow="Catalogue"
        title="Library"
        description={description}
        actions={
          <Link href="/books/new" className={cn(buttonVariants({ size: 'lg' }), 'h-10 px-4')}>
            <Plus aria-hidden="true" />
            Add a book
          </Link>
        }
      />

      {initialLoading ? (
        <LibrarySkeleton />
      ) : failed ? (
        <ErrorState
          error={failed}
          onRetry={() => {
            books.mutate()
            reviews.mutate()
          }}
        />
      ) : bookList.length === 0 ? (
        <EmptyState
          title="The shelves are empty."
          action={
            <Link href="/books/new" className={cn(buttonVariants({ size: 'lg' }), 'h-10 px-4')}>
              <Plus aria-hidden="true" />
              Add the first book
            </Link>
          }
        >
          Add a book you own and it will appear here as a plate with its ratings and reviews.
        </EmptyState>
      ) : (
        <div className="grid grid-cols-2 gap-x-5 gap-y-9 sm:grid-cols-3 lg:grid-cols-4">
          {bookList.map((book) => (
            <BookCard
              key={book.uid}
              book={book}
              summary={summaries.get(book.uid)}
              owned={Boolean(user && book.user_uid === user.uid)}
            />
          ))}
        </div>
      )}
    </>
  )
}
