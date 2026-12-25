'use client'

import { useState } from 'react'
import { Loader2 } from 'lucide-react'
import { toast } from 'sonner'
import { TextAreaField } from '@/components/form-field'
import { FormAlert } from '@/components/states'
import { StarRatingInput } from '@/components/star-rating'
import { Button } from '@/components/ui/button'
import { apiFetch } from '@/lib/api-client'
import {
  REVIEWS_KEY,
  SESSION_KEY,
  bookReviewsKey,
  useRevalidate,
} from '@/lib/hooks/use-reader'
import { ApiError } from '@/lib/problems'
import type { Review } from '@/lib/types'
import { fieldErrors, reviewPayloadSchema } from '@/lib/validation'

type FormProblem = { title: string; detail: string; resolution?: string }

export function ReviewForm({
  bookUid,
  initial,
  onDone,
  onCancel,
}: {
  bookUid: string
  initial?: Review
  onDone?: () => void
  onCancel?: () => void
}) {
  const revalidate = useRevalidate()
  const [rating, setRating] = useState(initial?.rating ?? 0)
  const [text, setText] = useState(initial?.review_text ?? '')
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [formProblem, setFormProblem] = useState<FormProblem | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const fieldSuffix = initial ? initial.uid : 'new'

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFormProblem(null)

    const parsed = reviewPayloadSchema.safeParse({ rating, review_text: text })
    if (!parsed.success) {
      setErrors(fieldErrors(parsed.error))
      return
    }
    setErrors({})
    setSubmitting(true)
    try {
      if (initial) {
        await apiFetch<Review>(`/api/reviews/${initial.uid}`, { method: 'PATCH', body: parsed.data })
        toast.success('Review updated.')
      } else {
        await apiFetch<Review>(`/api/reviews/book/${bookUid}`, { method: 'POST', body: parsed.data })
        toast.success('Review posted.')
      }
      await revalidate([bookReviewsKey(bookUid), REVIEWS_KEY, SESSION_KEY])
      if (!initial) {
        setRating(0)
        setText('')
      }
      onDone?.()
    } catch (error) {
      if (error instanceof ApiError) {
        setFormProblem({ title: error.title, detail: error.detail, resolution: error.resolution })
      } else {
        setFormProblem({ title: 'Could not save your review', detail: 'Check your connection and try again.' })
      }
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      noValidate
      aria-busy={submitting}
      className="flex flex-col gap-4 rounded-lg border border-border bg-card p-5"
    >
      {formProblem ? (
        <FormAlert tone="error" title={formProblem.title}>
          {formProblem.detail}
          {formProblem.resolution ? ` ${formProblem.resolution}` : ''}
        </FormAlert>
      ) : null}

      <div className="flex flex-col gap-2">
        <span className="text-sm font-medium" aria-hidden="true">
          Rating
        </span>
        <StarRatingInput value={rating} onChange={setRating} name={`rating-${fieldSuffix}`} disabled={submitting} />
        {errors.rating ? <p className="text-sm text-destructive">{errors.rating}</p> : null}
      </div>

      <TextAreaField
        id={`review-text-${fieldSuffix}`}
        label="Your note"
        placeholder="What stayed with you?"
        maxLength={5000}
        rows={4}
        value={text}
        onChange={(event) => setText(event.target.value)}
        error={errors.review_text}
        disabled={submitting}
        required
      />

      <div className="flex flex-wrap items-center gap-2">
        <Button type="submit" size="lg" className="h-9 px-4" disabled={submitting}>
          {submitting ? <Loader2 className="animate-spin" aria-hidden="true" /> : null}
          {submitting ? 'Saving…' : initial ? 'Save review' : 'Post review'}
        </Button>
        {onCancel ? (
          <Button
            type="button"
            variant="ghost"
            size="lg"
            className="h-9 px-3"
            onClick={onCancel}
            disabled={submitting}
          >
            Cancel
          </Button>
        ) : null}
      </div>
    </form>
  )
}
