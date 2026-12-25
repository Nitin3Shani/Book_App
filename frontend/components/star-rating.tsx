'use client'

import { useState } from 'react'
import { Star } from 'lucide-react'
import { cn } from '@/lib/utils'

const STARS = [1, 2, 3, 4, 5]

export function StarRating({ rating, className }: { rating: number; className?: string }) {
  const rounded = Math.round(rating)
  return (
    <span
      role="img"
      aria-label={`Rated ${rating.toFixed(1)} out of 5`}
      className={cn('inline-flex items-center gap-0.5 align-middle', className)}
    >
      {STARS.map((star) => (
        <Star
          key={star}
          aria-hidden="true"
          strokeWidth={1.75}
          className={cn(
            'size-3.5',
            star <= rounded ? 'fill-stamp text-stamp' : 'fill-transparent text-muted-foreground/45',
          )}
        />
      ))}
    </span>
  )
}

const RATING_WORDS: Record<number, string> = {
  1: 'Not for me',
  2: 'It was fine',
  3: 'Liked it',
  4: 'Really liked it',
  5: 'Loved it',
}

export function StarRatingInput({
  value,
  onChange,
  name = 'rating',
  disabled = false,
}: {
  value: number
  onChange: (rating: number) => void
  name?: string
  disabled?: boolean
}) {
  const [hovered, setHovered] = useState(0)
  const shown = hovered || value

  return (
    <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
      <div
        role="radiogroup"
        aria-label="Star rating, 1 to 5"
        className="flex items-center gap-0.5"
        onMouseLeave={() => setHovered(0)}
      >
        {STARS.map((star) => (
          <label
            key={star}
            className={cn('cursor-pointer rounded-sm p-0.5', disabled && 'cursor-not-allowed opacity-60')}
            onMouseEnter={() => setHovered(star)}
          >
            <input
              type="radio"
              name={name}
              value={star}
              checked={value === star}
              disabled={disabled}
              onChange={() => onChange(star)}
              className="peer sr-only"
            />
            <Star
              aria-hidden="true"
              strokeWidth={1.75}
              className={cn(
                'size-6 rounded-sm transition-colors peer-focus-visible:ring-2 peer-focus-visible:ring-ring peer-focus-visible:ring-offset-2 peer-focus-visible:ring-offset-background',
                star <= shown ? 'fill-stamp text-stamp' : 'fill-transparent text-muted-foreground/50',
              )}
            />
            <span className="sr-only">
              {star} star{star === 1 ? '' : 's'}
            </span>
          </label>
        ))}
      </div>
      <span className="text-sm text-muted-foreground" aria-live="polite">
        {shown ? RATING_WORDS[shown] : 'Choose a rating'}
      </span>
    </div>
  )
}
