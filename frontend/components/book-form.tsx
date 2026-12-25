'use client'

import { useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { Loader2 } from 'lucide-react'
import { toast } from 'sonner'
import { TextField } from '@/components/form-field'
import { FormAlert } from '@/components/states'
import { Button, buttonVariants } from '@/components/ui/button'
import { apiFetch } from '@/lib/api-client'
import { formatDateOnly } from '@/lib/format'
import { BOOKS_KEY, MY_BOOKS_KEY, SESSION_KEY, bookKey, useRevalidate } from '@/lib/hooks/use-reader'
import { ApiError } from '@/lib/problems'
import type { Book } from '@/lib/types'
import { cn } from '@/lib/utils'
import { bookPayloadSchema, bookUpdateSchema, fieldErrors } from '@/lib/validation'

const LANGUAGE_SUGGESTIONS = ['English', 'Hindi', 'Marathi', 'Tamil', 'Bengali', 'Urdu', 'Spanish', 'French', 'German']

type FormProblem = { title: string; detail: string; resolution?: string }

function priceToInput(price: string | number): string {
  const amount = typeof price === 'number' ? price : Number(price)
  return Number.isFinite(amount) ? amount.toFixed(2) : ''
}

export function BookForm({ book }: { book?: Book }) {
  const isEdit = Boolean(book)
  const router = useRouter()
  const revalidate = useRevalidate()

  const [values, setValues] = useState({
    title: book?.title ?? '',
    author: book?.author ?? '',
    publisher: book?.publisher ?? '',
    publish_date: book?.publish_date ?? '',
    price: book ? priceToInput(book.price) : '',
    language: book?.language ?? '',
  })
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [formProblem, setFormProblem] = useState<FormProblem | null>(null)
  const [submitting, setSubmitting] = useState(false)

  function update(field: keyof typeof values) {
    return (event: React.ChangeEvent<HTMLInputElement>) => {
      setValues((current) => ({ ...current, [field]: event.target.value }))
    }
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFormProblem(null)

    const payload = {
      title: values.title,
      author: values.author,
      publisher: values.publisher,
      price: values.price,
      language: values.language,
    }

    const parsed = book
      ? bookUpdateSchema.safeParse(payload)
      : bookPayloadSchema.safeParse({ ...payload, publish_date: values.publish_date })

    if (!parsed.success) {
      setErrors(fieldErrors(parsed.error))
      return
    }

    setErrors({})
    setSubmitting(true)
    try {
      let saved: Book
      if (book) {
        saved = await apiFetch<Book>(bookKey(book.uid), { method: 'PATCH', body: parsed.data })
        await revalidate([BOOKS_KEY, MY_BOOKS_KEY, bookKey(book.uid), SESSION_KEY])
        toast.success('Changes saved.')
      } else {
        saved = await apiFetch<Book>('/api/books', { method: 'POST', body: parsed.data })
        await revalidate([BOOKS_KEY, MY_BOOKS_KEY, SESSION_KEY])
        toast.success(`${saved.title} is on the shelves.`)
      }
      router.push(`/books/${saved.uid}`)
    } catch (error) {
      if (error instanceof ApiError) {
        setFormProblem({ title: error.title, detail: error.detail, resolution: error.resolution })
      } else {
        setFormProblem({ title: 'Could not save the book', detail: 'Check your connection and try again.' })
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
      className="flex max-w-2xl flex-col gap-6 rounded-lg border border-border bg-card p-6 sm:p-8"
    >
      {formProblem ? (
        <FormAlert tone="error" title={formProblem.title}>
          {formProblem.detail}
          {formProblem.resolution ? ` ${formProblem.resolution}` : ''}
        </FormAlert>
      ) : null}

      <TextField
        id="title"
        label="Title"
        maxLength={200}
        placeholder="The book's title"
        value={values.title}
        onChange={update('title')}
        error={errors.title}
        disabled={submitting}
        required
      />

      <div className="grid gap-5 sm:grid-cols-2">
        <TextField
          id="author"
          label="Author"
          maxLength={100}
          placeholder="Who wrote it"
          value={values.author}
          onChange={update('author')}
          error={errors.author}
          disabled={submitting}
          required
        />
        <TextField
          id="publisher"
          label="Publisher"
          maxLength={100}
          placeholder="Who printed it"
          value={values.publisher}
          onChange={update('publisher')}
          error={errors.publisher}
          disabled={submitting}
          required
        />
      </div>

      <div className="grid gap-5 sm:grid-cols-2">
        {book ? (
          <div className="flex flex-col gap-1.5">
            <span className="text-sm font-medium">Publication date</span>
            <div className="flex h-10 items-center rounded-lg border border-border bg-muted px-3 text-sm text-muted-foreground">
              {formatDateOnly(book.publish_date)}
            </div>
            <p className="text-sm leading-relaxed text-muted-foreground">
              Publication dates cannot be changed after a book is added.
            </p>
          </div>
        ) : (
          <TextField
            id="publish_date"
            label="Publication date"
            type="date"
            value={values.publish_date}
            onChange={update('publish_date')}
            error={errors.publish_date}
            disabled={submitting}
            required
          />
        )}
        <TextField
          id="price"
          label="Price"
          inputMode="decimal"
          placeholder="12.50"
          hint="Numbers only, up to two decimal places."
          value={values.price}
          onChange={update('price')}
          error={errors.price}
          disabled={submitting}
          required
        />
      </div>

      <TextField
        id="language"
        label="Language"
        list="language-options"
        maxLength={50}
        placeholder="English"
        value={values.language}
        onChange={update('language')}
        error={errors.language}
        disabled={submitting}
        required
      />
      <datalist id="language-options">
        {LANGUAGE_SUGGESTIONS.map((language) => (
          <option key={language} value={language} />
        ))}
      </datalist>

      <div className="flex flex-wrap items-center gap-2 border-t border-border pt-5">
        <Button type="submit" size="lg" className="h-10 px-4" disabled={submitting}>
          {submitting ? <Loader2 className="animate-spin" aria-hidden="true" /> : null}
          {submitting ? 'Saving…' : isEdit ? 'Save changes' : 'Add to library'}
        </Button>
        <Link
          href={book ? `/books/${book.uid}` : '/library'}
          className={cn(buttonVariants({ variant: 'ghost', size: 'lg' }), 'h-10 px-3')}
        >
          Cancel
        </Link>
      </div>
    </form>
  )
}
