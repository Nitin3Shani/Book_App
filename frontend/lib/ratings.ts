import type { Review } from './types'

export type RatingSummary = {
  average: number | null
  count: number
}

export function summarizeReviews(reviews: Pick<Review, 'rating'>[]): RatingSummary {
  if (reviews.length === 0) return { average: null, count: 0 }
  const total = reviews.reduce((sum, review) => sum + review.rating, 0)
  return { average: total / reviews.length, count: reviews.length }
}

export function summarizeByBook(reviews: Review[]): Map<string, RatingSummary> {
  const grouped = new Map<string, number[]>()
  for (const review of reviews) {
    const ratings = grouped.get(review.book_id)
    if (ratings) {
      ratings.push(review.rating)
    } else {
      grouped.set(review.book_id, [review.rating])
    }
  }
  const summaries = new Map<string, RatingSummary>()
  for (const [bookId, ratings] of grouped) {
    const total = ratings.reduce((sum, rating) => sum + rating, 0)
    summaries.set(bookId, { average: total / ratings.length, count: ratings.length })
  }
  return summaries
}

export function formatRating(average: number | null): string {
  return average === null ? '—' : average.toFixed(1)
}
