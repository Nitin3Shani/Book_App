'use client'

import { useMemo, useState } from 'react'
import { Pencil, Trash2 } from 'lucide-react'
import { toast } from 'sonner'
import { ConfirmDialog } from '@/components/confirm-dialog'
import { ReviewForm } from '@/components/review-form'
import { StarRating } from '@/components/star-rating'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { apiFetch } from '@/lib/api-client'
import { formatDateTime, fullName, reviewAuthorLabel } from '@/lib/format'
import { REVIEWS_KEY, SESSION_KEY, bookReviewsKey, useRevalidate, useSession } from '@/lib/hooks/use-reader'
import { ApiError } from '@/lib/problems'
import type { Review } from '@/lib/types'

export function ReviewSection({
  bookUid,
  reviews,
  isLoading,
  error,
  onRetry,
}: {
  bookUid: string
  reviews?: Review[]
  isLoading: boolean
  error?: unknown
  onRetry: () => void
}) {
  const { user } = useSession()
  const revalidate = useRevalidate()
  const [editingId, setEditingId] = useState<string | null>(null)
  const [deleting, setDeleting] = useState<Review | null>(null)
  const [removing, setRemoving] = useState(false)

  const sorted = useMemo(
    () => [...(reviews ?? [])].sort((a, b) => b.created_at.localeCompare(a.created_at)),
    [reviews],
  )

  async function removeReview() {
    if (!deleting) return
    setRemoving(true)
    try {
      await apiFetch<void>(`/api/reviews/${deleting.uid}`, { method: 'DELETE' })
      await revalidate([bookReviewsKey(bookUid), REVIEWS_KEY, SESSION_KEY])
      toast.success('Review deleted.')
      setDeleting(null)
      if (editingId === deleting.uid) setEditingId(null)
    } catch (problem) {
      toast.error(problem instanceof ApiError ? problem.detail : 'Could not delete the review.')
    } finally {
      setRemoving(false)
    }
  }

  return (
    <section aria-labelledby="reviews-heading" className="mt-14 border-t border-border pt-10">
      <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-xs font-medium uppercase tracking-[0.2em] text-muted-foreground">Readers&apos; notes</p>
          <h2 id="reviews-heading" className="mt-1.5 font-serif text-3xl tracking-tight">
            Reviews
            {sorted.length > 0 ? <span className="ml-2 text-2xl text-muted-foreground tabular">({sorted.length})</span> : null}
          </h2>
        </div>
      </div>

      <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)]">
        <div className="flex flex-col gap-3">
          <h3 className="font-serif text-xl">Leave a note</h3>
          <ReviewForm bookUid={bookUid} />
        </div>

        <div className="flex flex-col gap-4">
          {isLoading && !reviews ? (
            <>
              <Skeleton className="h-32 w-full rounded-lg" />
              <Skeleton className="h-32 w-full rounded-lg" />
            </>
          ) : error && !reviews ? (
            <div role="alert" className="flex flex-col items-start gap-2 rounded-lg border border-border bg-card p-5">
              <p className="font-medium">Reviews could not be loaded</p>
              <p className="text-sm leading-relaxed text-muted-foreground">
                {problemMessage(error)}
              </p>
              <Button variant="outline" size="sm" className="mt-1 h-8 px-3" onClick={onRetry}>
                Try again
              </Button>
            </div>
          ) : sorted.length === 0 ? (
            <div className="rounded-lg border border-dashed border-border bg-card/60 p-6 text-sm leading-relaxed text-muted-foreground">
              No notes on this book yet. Yours would be the first — say what you thought while it is still fresh.
            </div>
          ) : (
            <ul className="flex flex-col gap-4">
              {sorted.map((review) => {
                const isOwn = Boolean(user && review.user_id === user.uid)
                const editing = editingId === review.uid
                const author = isOwn && user ? fullName(user.first_name, user.last_name) || user.username : reviewAuthorLabel(review)
                return (
                  <li key={review.uid}>
                    <article className="rounded-lg border border-border bg-card p-5">
                      <div className="flex flex-wrap items-start justify-between gap-3">
                        <div className="flex items-center gap-3">
                          <span
                            className="flex size-8 shrink-0 items-center justify-center rounded-full bg-secondary text-xs font-semibold text-secondary-foreground"
                            aria-hidden="true"
                          >
                            {review.user_id.slice(-2).toUpperCase()}
                          </span>
                          <div>
                            <p className="flex items-center gap-2 text-sm font-medium">
                              {author}
                              {isOwn ? (
                                <span className="rounded-[2px] bg-stamp/12 px-1.5 py-0.5 text-[0.65rem] font-semibold tracking-wider text-stamp uppercase">
                                  You
                                </span>
                              ) : null}
                            </p>
                            <p className="tabular text-xs text-muted-foreground">{formatDateTime(review.created_at)}</p>
                          </div>
                        </div>
                        <StarRating rating={review.rating} />
                      </div>

                      {editing ? (
                        <div className="mt-4">
                          <ReviewForm
                            bookUid={bookUid}
                            initial={review}
                            onDone={() => setEditingId(null)}
                            onCancel={() => setEditingId(null)}
                          />
                        </div>
                      ) : (
                        <>
                          <p className="mt-3 text-sm leading-relaxed whitespace-pre-line text-foreground/90">
                            {review.review_text}
                          </p>
                          {isOwn ? (
                            <div className="mt-3 flex items-center gap-1">
                              <Button variant="ghost" size="sm" className="h-7 px-2" onClick={() => setEditingId(review.uid)}>
                                <Pencil aria-hidden="true" />
                                Edit
                              </Button>
                              <Button
                                variant="ghost"
                                size="sm"
                                className="h-7 px-2 text-destructive hover:bg-destructive/10 hover:text-destructive"
                                onClick={() => setDeleting(review)}
                              >
                                <Trash2 aria-hidden="true" />
                                Delete
                              </Button>
                            </div>
                          ) : null}
                        </>
                      )}
                    </article>
                  </li>
                )
              })}
            </ul>
          )}
        </div>
      </div>

      <ConfirmDialog
        open={Boolean(deleting)}
        onOpenChange={(open) => {
          if (!open && !removing) setDeleting(null)
        }}
        title="Delete this review?"
        description="Your rating and note will be removed from the book. This cannot be undone."
        confirmLabel="Delete review"
        pendingLabel="Deleting…"
        pending={removing}
        onConfirm={removeReview}
      />
    </section>
  )
}

function problemMessage(error: unknown): string {
  return error instanceof ApiError ? error.detail : 'Check your connection and try again.'
}
