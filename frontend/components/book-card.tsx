import Link from 'next/link'
import { BookPlate } from '@/components/book-plate'
import { StarRating } from '@/components/star-rating'
import { formatRating, type RatingSummary } from '@/lib/ratings'
import type { Book } from '@/lib/types'

export function BookCard({
  book,
  summary,
  owned = false,
}: {
  book: Pick<Book, 'uid' | 'title' | 'author' | 'publisher'>
  summary?: RatingSummary
  owned?: boolean
}) {
  return (
    <Link
      href={`/books/${book.uid}`}
      className="group flex flex-col gap-3 rounded-lg outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background"
    >
      <div className="relative transition-transform duration-200 ease-out group-hover:-translate-y-1">
        <BookPlate book={book} decorative />
        {owned ? (
          <span className="absolute top-2 right-2 rounded-[2px] bg-background/90 px-1.5 py-0.5 text-[0.65rem] font-medium tracking-[0.14em] text-foreground uppercase shadow-sm">
            Yours
          </span>
        ) : null}
      </div>
      <div className="flex flex-col gap-1">
        <h2 className="line-clamp-2 font-serif text-xl leading-tight text-balance transition-colors group-hover:text-primary">
          {book.title}
        </h2>
        <p className="line-clamp-1 text-sm text-muted-foreground">{book.author}</p>
        <div className="mt-1 flex flex-wrap items-center gap-x-2 gap-y-1 text-sm text-muted-foreground">
          {summary && summary.count > 0 ? (
            <>
              <StarRating rating={summary.average ?? 0} />
              <span className="tabular font-medium text-foreground">{formatRating(summary.average)}</span>
              <span aria-hidden="true">·</span>
              <span>
                {summary.count} review{summary.count === 1 ? '' : 's'}
              </span>
            </>
          ) : (
            <span>No reviews yet</span>
          )}
        </div>
      </div>
    </Link>
  )
}
