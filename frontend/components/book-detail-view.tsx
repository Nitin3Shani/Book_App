'use client'

import { useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { ArrowLeft, Pencil, Trash2 } from 'lucide-react'
import { toast } from 'sonner'
import { BookPlate } from '@/components/book-plate'
import { ConfirmDialog } from '@/components/confirm-dialog'
import { ReviewSection } from '@/components/review-section'
import { StarRating } from '@/components/star-rating'
import { EmptyState, ErrorState } from '@/components/states'
import { Button, buttonVariants } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { apiFetch } from '@/lib/api-client'
import { formatDateOnly, formatDateTime, formatPrice, pluralize } from '@/lib/format'
import {
  BOOKS_KEY,
  MY_BOOKS_KEY,
  REVIEWS_KEY,
  SESSION_KEY,
  bookKey,
  useBook,
  useBookReviews,
  useRevalidate,
  useSession,
} from '@/lib/hooks/use-reader'
import { ApiError } from '@/lib/problems'
import { formatRating, summarizeReviews } from '@/lib/ratings'
import { cn } from '@/lib/utils'

function BackToLibrary() {
  return (
    <Link
      href="/library"
      className="inline-flex items-center gap-1.5 text-sm text-muted-foreground transition-colors hover:text-foreground"
    >
      <ArrowLeft className="size-4" aria-hidden="true" />
      Library
    </Link>
  )
}

function DetailSkeleton() {
  return (
    <div className="mt-6 grid gap-10 lg:grid-cols-[260px_minmax(0,1fr)] xl:grid-cols-[300px_minmax(0,1fr)]">
      <Skeleton className="aspect-[2/3] w-full max-w-[220px] rounded-[3px] lg:max-w-none" />
      <div className="flex flex-col gap-4">
        <Skeleton className="h-3.5 w-24" />
        <Skeleton className="h-12 w-11/12" />
        <Skeleton className="h-6 w-2/5" />
        <Skeleton className="mt-4 h-10 w-56" />
        <div className="mt-4 grid gap-4 sm:grid-cols-2">
          <Skeleton className="h-14 w-full" />
          <Skeleton className="h-14 w-full" />
          <Skeleton className="h-14 w-full" />
          <Skeleton className="h-14 w-full" />
        </div>
      </div>
    </div>
  )
}

export function BookDetailView({ uid }: { uid: string }) {
  const router = useRouter()
  const { user } = useSession()
  const book = useBook(uid)
  const reviews = useBookReviews(uid)
  const revalidate = useRevalidate()
  const [confirmOpen, setConfirmOpen] = useState(false)
  const [deleting, setDeleting] = useState(false)

  if (book.isLoading && !book.data) {
    return (
      <>
        <BackToLibrary />
        <DetailSkeleton />
      </>
    )
  }

  if (book.error && !book.data) {
    const notFound = book.error.code === 'BOOK_NOT_FOUND'
    return (
      <>
        <BackToLibrary />
        <div className="mt-8">
          {notFound ? (
            <EmptyState
              title="That book isn't on the shelves"
              action={
                <Link href="/library" className={cn(buttonVariants({ variant: 'outline', size: 'lg' }), 'h-9 px-4')}>
                  Back to the library
                </Link>
              }
            >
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

  const current = book.data
  const reviewList = reviews.data ?? []
  const summary = summarizeReviews(reviewList)
  const isOwner = Boolean(user && current.user_uid === user.uid)

  async function handleDelete() {
    setDeleting(true)
    try {
      await apiFetch<void>(bookKey(uid), { method: 'DELETE' })
      await revalidate([BOOKS_KEY, MY_BOOKS_KEY, REVIEWS_KEY, SESSION_KEY, bookKey(uid), `/api/reviews/book/${uid}`])
      toast.success(`${current.title} was removed from the library.`)
      setConfirmOpen(false)
      router.replace('/library')
    } catch (problem) {
      toast.error(problem instanceof ApiError ? problem.detail : 'Could not delete the book.')
      setDeleting(false)
    }
  }

  return (
    <>
      <BackToLibrary />

      <article className="mt-6 grid gap-10 lg:grid-cols-[260px_minmax(0,1fr)] xl:grid-cols-[300px_minmax(0,1fr)]">
        <div className="lg:sticky lg:top-24 lg:self-start">
          <BookPlate book={current} size="lg" decorative className="max-w-[220px] lg:max-w-none" />
        </div>

        <div className="min-w-0">
          <p className="text-xs font-medium uppercase tracking-[0.2em] text-muted-foreground">On the shelves</p>
          <h1 className="mt-2 font-serif text-4xl leading-[1.05] tracking-tight text-balance sm:text-5xl">
            {current.title}
          </h1>
          <p className="mt-3 text-lg text-muted-foreground">
            by <span className="text-foreground">{current.author}</span>
          </p>

          <div className="mt-5 flex flex-wrap items-center gap-x-3 gap-y-2">
            {summary.average !== null ? (
              <>
                <span className="font-serif text-3xl leading-none tabular">{formatRating(summary.average)}</span>
                <StarRating rating={summary.average} />
                <span className="text-sm text-muted-foreground">
                  from {pluralize(summary.count, 'review')}
                </span>
              </>
            ) : (
              <span className="text-sm text-muted-foreground">
                {reviews.isLoading ? 'Gathering reviews…' : 'No ratings yet — be the first to leave a note.'}
              </span>
            )}
          </div>

          {isOwner ? (
            <div className="mt-6 flex flex-wrap items-center gap-2">
              <Link
                href={`/books/${current.uid}/edit`}
                className={cn(buttonVariants({ variant: 'outline', size: 'lg' }), 'h-9 px-3.5')}
              >
                <Pencil aria-hidden="true" />
                Edit details
              </Link>
              <Button
                variant="ghost"
                size="lg"
                className="h-9 px-3.5 text-destructive hover:bg-destructive/10 hover:text-destructive"
                onClick={() => setConfirmOpen(true)}
              >
                <Trash2 aria-hidden="true" />
                Delete book
              </Button>
            </div>
          ) : null}

          <dl className="mt-8 grid gap-x-8 gap-y-5 border-t border-border pt-6 sm:grid-cols-2">
            <Meta label="Publisher" value={current.publisher} />
            <Meta label="Published" value={formatDateOnly(current.publish_date)} />
            <Meta label="Language" value={current.language} />
            <Meta label="Price" value={formatPrice(current.price)} />
            <Meta label="Added" value={formatDateTime(current.created_at)} />
            <Meta label="Last updated" value={formatDateTime(current.updated_at)} />
          </dl>
        </div>
      </article>

      <ReviewSection
        bookUid={uid}
        reviews={reviews.data}
        isLoading={reviews.isLoading}
        error={reviews.error}
        onRetry={() => reviews.mutate()}
      />

      <ConfirmDialog
        open={confirmOpen}
        onOpenChange={(open) => {
          if (!deleting) setConfirmOpen(open)
        }}
        title={`Delete “${current.title}”?`}
        description="The book leaves the library together with its reviews. This cannot be undone."
        confirmLabel="Delete book"
        pendingLabel="Deleting…"
        pending={deleting}
        onConfirm={handleDelete}
      />
    </>
  )
}

function Meta({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex flex-col gap-1">
      <dt className="text-xs font-medium uppercase tracking-[0.16em] text-muted-foreground">{label}</dt>
      <dd className="tabular text-base text-foreground">{value}</dd>
    </div>
  )
}
