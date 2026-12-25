'use client'

import Link from 'next/link'
import { ChevronRight } from 'lucide-react'
import { BookPlate } from '@/components/book-plate'
import { StarRating } from '@/components/star-rating'
import { PageHeader } from '@/components/states'
import { Skeleton } from '@/components/ui/skeleton'
import { formatDateTime, formatMonthYear, fullName, initials, pluralize } from '@/lib/format'
import { useBooks, useSession } from '@/lib/hooks/use-reader'
import { formatRating, summarizeReviews } from '@/lib/ratings'

export function ProfileView() {
  const { user } = useSession()
  const catalog = useBooks()

  if (!user) {
    return (
      <div className="flex flex-col gap-4">
        <Skeleton className="h-4 w-24" />
        <Skeleton className="h-12 w-64" />
        <Skeleton className="h-40 w-full rounded-lg" />
      </div>
    )
  }

  const name = fullName(user.first_name, user.last_name) || user.username
  const books = [...user.books].sort((a, b) => b.created_at.localeCompare(a.created_at))
  const reviews = [...user.reviews].sort((a, b) => b.created_at.localeCompare(a.created_at))
  const givenSummary = summarizeReviews(reviews)
  const bookById = new Map([...books, ...(catalog.data ?? [])].map((book) => [book.uid, book]))
  const roleLabel = user.role === 'admin' ? 'Admin' : 'Reader'

  return (
    <>
      <PageHeader
        eyebrow="Reader file"
        title={name}
        description={`@${user.username} · reading with Bookly since ${formatMonthYear(user.created_at)}`}
      />

      <section aria-label="Account summary" className="rounded-lg border border-border bg-card p-6 sm:p-8">
        <div className="flex flex-wrap items-center gap-4">
          <span
            className="flex size-14 items-center justify-center rounded-full bg-primary font-serif text-xl text-primary-foreground"
            aria-hidden="true"
          >
            {initials(user.first_name, user.last_name)}
          </span>
          <div className="min-w-0">
            <p className="font-serif text-2xl leading-tight">{name}</p>
            <p className="text-sm text-muted-foreground">{user.email}</p>
          </div>
          <span className="ml-auto rounded-[2px] border border-border bg-background px-2 py-1 text-xs font-medium tracking-[0.14em] text-muted-foreground uppercase">
            {roleLabel}
          </span>
        </div>

        <dl className="mt-7 grid grid-cols-1 gap-5 border-t border-border pt-6 sm:grid-cols-3">
          <div className="flex flex-col gap-1">
            <dt className="text-xs font-medium uppercase tracking-[0.16em] text-muted-foreground">Books added</dt>
            <dd className="font-serif text-3xl leading-none tabular">{books.length}</dd>
            <dd className="text-sm text-muted-foreground">{pluralize(books.length, 'book')} on the shelves</dd>
          </div>
          <div className="flex flex-col gap-1">
            <dt className="text-xs font-medium uppercase tracking-[0.16em] text-muted-foreground">Reviews written</dt>
            <dd className="font-serif text-3xl leading-none tabular">{reviews.length}</dd>
            <dd className="text-sm text-muted-foreground">{pluralize(reviews.length, 'note')} left for other readers</dd>
          </div>
          <div className="flex flex-col gap-1">
            <dt className="text-xs font-medium uppercase tracking-[0.16em] text-muted-foreground">Average rating given</dt>
            <dd className="flex items-center gap-2">
              <span className="font-serif text-3xl leading-none tabular">{formatRating(givenSummary.average)}</span>
              {givenSummary.average !== null ? <StarRating rating={givenSummary.average} /> : null}
            </dd>
            <dd className="text-sm text-muted-foreground">
              {givenSummary.count > 0 ? 'Across every review you wrote' : 'Review a book to see it here'}
            </dd>
          </div>
        </dl>
      </section>

      <section aria-labelledby="profile-books" className="mt-12">
        <div className="mb-4 flex items-end justify-between gap-3">
          <h2 id="profile-books" className="font-serif text-3xl tracking-tight">
            Books added
          </h2>
          <Link
            href="/my-books"
            className="text-sm text-muted-foreground underline-offset-4 hover:text-foreground hover:underline"
          >
            Manage
          </Link>
        </div>

        {books.length === 0 ? (
          <p className="rounded-lg border border-dashed border-border bg-card/60 p-6 text-sm leading-relaxed text-muted-foreground">
            You have not added any books yet. Use &ldquo;Add a book&rdquo; on the library page to put your first one on
            the shelves.
          </p>
        ) : (
          <ul className="grid gap-3 sm:grid-cols-2">
            {books.map((book) => (
              <li key={book.uid}>
                <Link
                  href={`/books/${book.uid}`}
                  className="group flex items-center gap-4 rounded-lg border border-border bg-card p-3 transition-colors hover:border-primary/40"
                >
                  <div className="w-11 shrink-0">
                    <BookPlate book={book} size="sm" decorative />
                  </div>
                  <div className="min-w-0 flex-1">
                    <p className="truncate font-serif text-lg leading-tight group-hover:text-primary">{book.title}</p>
                    <p className="truncate text-sm text-muted-foreground">{book.author}</p>
                  </div>
                  <ChevronRight className="size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section aria-labelledby="profile-reviews" className="mt-12">
        <h2 id="profile-reviews" className="mb-4 font-serif text-3xl tracking-tight">
          Reviews written
        </h2>

        {reviews.length === 0 ? (
          <p className="rounded-lg border border-dashed border-border bg-card/60 p-6 text-sm leading-relaxed text-muted-foreground">
            You have not written a review yet. Open any book and leave a rating and a note.
          </p>
        ) : (
          <ul className="flex flex-col gap-3">
            {reviews.map((review) => {
              const book = bookById.get(review.book_id)
              return (
                <li key={review.uid}>
                  <article className="rounded-lg border border-border bg-card p-5">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="min-w-0">
                        {book ? (
                          <Link
                            href={`/books/${book.uid}`}
                            className="font-serif text-xl leading-tight underline-offset-4 hover:underline"
                          >
                            {book.title}
                          </Link>
                        ) : (
                          <p className="font-serif text-xl leading-tight">A book on the shelves</p>
                        )}
                        <p className="tabular mt-1 text-xs text-muted-foreground">{formatDateTime(review.created_at)}</p>
                      </div>
                      <StarRating rating={review.rating} />
                    </div>
                    <p className="mt-3 line-clamp-4 text-sm leading-relaxed whitespace-pre-line text-foreground/90">
                      {review.review_text}
                    </p>
                  </article>
                </li>
              )
            })}
          </ul>
        )}
      </section>
    </>
  )
}
