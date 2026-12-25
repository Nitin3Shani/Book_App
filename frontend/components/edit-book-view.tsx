'use client'

import Link from 'next/link'
import { ArrowLeft } from 'lucide-react'
import { BookForm } from '@/components/book-form'
import { EmptyState, ErrorState, PageHeader } from '@/components/states'
import { buttonVariants } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { useBook, useSession } from '@/lib/hooks/use-reader'
import { cn } from '@/lib/utils'

export function EditBookView({ uid }: { uid: string }) {
  const { user } = useSession()
  const book = useBook(uid)

  if (book.isLoading && !book.data) {
    return (
      <>
        <Skeleton className="h-4 w-28" />
        <div className="mt-6 flex flex-col gap-4">
          <Skeleton className="h-4 w-20" />
          <Skeleton className="h-12 w-72" />
        </div>
        <Skeleton className="mt-8 h-96 w-full max-w-2xl rounded-lg" />
      </>
    )
  }

  if (book.error && !book.data) {
    return (
      <>
        <BackToBook uid={uid} label="Back to the book" />
        <div className="mt-8">
          {book.error.code === 'BOOK_NOT_FOUND' ? (
            <EmptyState title="That book isn't on the shelves">
              It may have been removed, or the link might be mistyped.
            </EmptyState>
          ) : (
            <ErrorState error={book.error} onRetry={() => book.mutate()} />
          )}
        </div>
      </>
    )
  }

  if (!book.data) return null

  const isOwner = Boolean(user && book.data.user_uid === user.uid)

  if (!isOwner) {
    return (
      <>
        <BackToBook uid={uid} />
        <div className="mt-8">
          <EmptyState
            title="Only the reader who added this book can edit it"
            action={
              <Link href={`/books/${uid}`} className={cn(buttonVariants({ variant: 'outline' }), 'h-9 px-4')}>
                View the book
              </Link>
            }
          >
            The book itself and its reviews are still open to everyone.
          </EmptyState>
        </div>
      </>
    )
  }

  return (
    <>
      <BackToBook uid={uid} />
      <div className="mt-6">
        <PageHeader
          eyebrow="Edit book"
          title={book.data.title}
          description="Update the details readers see on the shelf. Reviews stay untouched."
        />
        <BookForm book={book.data} />
      </div>
    </>
  )
}

function BackToBook({ uid, label = 'Back to the book' }: { uid: string; label?: string }) {
  return (
    <Link
      href={`/books/${uid}`}
      className="inline-flex items-center gap-1.5 text-sm text-muted-foreground transition-colors hover:text-foreground"
    >
      <ArrowLeft className="size-4" aria-hidden="true" />
      {label}
    </Link>
  )
}
