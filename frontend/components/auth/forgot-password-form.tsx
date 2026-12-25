'use client'

import { useState } from 'react'
import Link from 'next/link'
import { Loader2, MailCheck } from 'lucide-react'
import { TextField } from '@/components/form-field'
import { FormAlert } from '@/components/states'
import { Button, buttonVariants } from '@/components/ui/button'
import { apiFetch } from '@/lib/api-client'
import { ApiError } from '@/lib/problems'
import { cn } from '@/lib/utils'
import { fieldErrors, passwordResetRequestSchema } from '@/lib/validation'

type FormProblem = { title: string; detail: string; resolution?: string }

export function ForgotPasswordForm() {
  const [email, setEmail] = useState('')
  const [error, setError] = useState<string | undefined>()
  const [formProblem, setFormProblem] = useState<FormProblem | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [sent, setSent] = useState<{ message: string; email: string } | null>(null)

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFormProblem(null)

    const parsed = passwordResetRequestSchema.safeParse({ email })
    if (!parsed.success) {
      setError(fieldErrors(parsed.error).email)
      return
    }
    setError(undefined)
    setSubmitting(true)
    try {
      const result = await apiFetch<{ message: string }>('/api/auth/password-reset-request', {
        method: 'POST',
        body: parsed.data,
      })
      setSent({ message: result.message, email: parsed.data.email })
    } catch (problem) {
      if (problem instanceof ApiError) {
        setFormProblem({ title: problem.title, detail: problem.detail, resolution: problem.resolution })
      } else {
        setFormProblem({ title: 'Could not send the request', detail: 'Check your connection and try again.' })
      }
    } finally {
      setSubmitting(false)
    }
  }

  if (sent) {
    return (
      <div className="flex flex-col items-start gap-4">
        <span className="flex size-12 items-center justify-center rounded-full bg-primary/10 text-primary">
          <MailCheck className="size-6" aria-hidden="true" />
        </span>
        <h2 className="font-serif text-2xl leading-tight text-balance sm:text-3xl">Check your inbox</h2>
        <p className="text-base leading-relaxed text-muted-foreground">
          If an account exists for <span className="font-medium text-foreground">{sent.email}</span>, we sent it a reset
          link.
        </p>
        <FormAlert tone="info" title="What happens next">
          {sent.message} The link opens on Bookly and can only be used once.
        </FormAlert>
        <Link href="/login" className={cn(buttonVariants({ variant: 'outline', size: 'lg' }), 'mt-2 h-10 w-full')}>
          Back to sign in
        </Link>
      </div>
    )
  }

  return (
    <form onSubmit={handleSubmit} noValidate aria-busy={submitting} className="flex flex-col gap-5">
      {formProblem ? (
        <FormAlert tone="error" title={formProblem.title}>
          {formProblem.detail}
          {formProblem.resolution ? ` ${formProblem.resolution}` : ''}
        </FormAlert>
      ) : null}

      <TextField
        id="email"
        label="Email"
        type="email"
        inputMode="email"
        autoComplete="email"
        placeholder="you@example.com"
        hint="We will send a reset link if an account uses this address."
        value={email}
        onChange={(event) => setEmail(event.target.value)}
        error={error}
        required
      />

      <Button type="submit" size="lg" className="h-10 w-full" disabled={submitting}>
        {submitting ? <Loader2 className="animate-spin" aria-hidden="true" /> : null}
        {submitting ? 'Sending…' : 'Send reset link'}
      </Button>
    </form>
  )
}
