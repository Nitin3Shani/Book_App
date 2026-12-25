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
import { fieldErrors, signupPayloadSchema } from '@/lib/validation'

type FormProblem = { title: string; detail: string; resolution?: string }
type CreatedAccount = { email: string; message: string }

export function SignupForm() {
  const [values, setValues] = useState({
    first_name: '',
    last_name: '',
    username: '',
    email: '',
    password: '',
    confirm_password: '',
  })
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [formProblem, setFormProblem] = useState<FormProblem | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [created, setCreated] = useState<CreatedAccount | null>(null)

  function update(field: keyof typeof values) {
    return (event: React.ChangeEvent<HTMLInputElement>) => {
      setValues((current) => ({ ...current, [field]: event.target.value }))
    }
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFormProblem(null)

    const payload = {
      username: values.username,
      email: values.email,
      password: values.password,
      first_name: values.first_name,
      last_name: values.last_name,
    }
    const parsed = signupPayloadSchema.safeParse(payload)
    const nextErrors: Record<string, string> = parsed.success ? {} : fieldErrors(parsed.error)
    if (values.confirm_password !== values.password) {
      nextErrors.confirm_password = 'Passwords do not match.'
    } else if (!values.confirm_password) {
      nextErrors.confirm_password = 'Confirm your password.'
    }
    setErrors(nextErrors)
    if (!parsed.success || Object.keys(nextErrors).length > 0) return

    setSubmitting(true)
    try {
      const result = await apiFetch<{ message: string }>('/api/auth/signup', { method: 'POST', body: parsed.data })
      setCreated({ email: parsed.data.email, message: result.message })
    } catch (error) {
      if (error instanceof ApiError) {
        setFormProblem({ title: error.title, detail: error.detail, resolution: error.resolution })
      } else {
        setFormProblem({ title: 'Could not create your account', detail: 'Check your connection and try again.' })
      }
    } finally {
      setSubmitting(false)
    }
  }

  if (created) {
    return (
      <div className="flex flex-col items-start gap-4">
        <span className="flex size-12 items-center justify-center rounded-full bg-primary/10 text-primary">
          <MailCheck className="size-6" aria-hidden="true" />
        </span>
        <h1 className="font-serif text-3xl leading-[1.1] tracking-tight text-balance sm:text-4xl">
          Check your inbox
        </h1>
        <p className="text-base leading-relaxed text-muted-foreground">
          Your account is ready. Open the link we sent to <span className="font-medium text-foreground">{created.email}</span>{' '}
          to verify it, then sign in.
        </p>
        <FormAlert tone="success" title={created.message}>
          The verification link opens on Bookly and expires after 60 minutes.
        </FormAlert>
        <Link href="/login" className={cn(buttonVariants({ size: 'lg' }), 'mt-2 h-10 w-full')}>
          Go to sign in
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

      <div className="grid gap-4 sm:grid-cols-2">
        <TextField
          id="first_name"
          label="First name"
          autoComplete="given-name"
          maxLength={50}
          value={values.first_name}
          onChange={update('first_name')}
          error={errors.first_name}
          required
        />
        <TextField
          id="last_name"
          label="Last name"
          autoComplete="family-name"
          maxLength={50}
          value={values.last_name}
          onChange={update('last_name')}
          error={errors.last_name}
          required
        />
      </div>

      <TextField
        id="username"
        label="Username"
        autoComplete="username"
        maxLength={50}
        hint="3 to 50 characters."
        value={values.username}
        onChange={update('username')}
        error={errors.username}
        required
      />

      <TextField
        id="email"
        label="Email"
        type="email"
        inputMode="email"
        autoComplete="email"
        placeholder="you@example.com"
        value={values.email}
        onChange={update('email')}
        error={errors.email}
        required
      />

      <TextField
        id="password"
        label="Password"
        type="password"
        autoComplete="new-password"
        hint="At least 8 characters."
        value={values.password}
        onChange={update('password')}
        error={errors.password}
        required
      />

      <TextField
        id="confirm_password"
        label="Confirm password"
        type="password"
        autoComplete="new-password"
        value={values.confirm_password}
        onChange={update('confirm_password')}
        error={errors.confirm_password}
        required
      />

      <Button type="submit" size="lg" className="h-10 w-full" disabled={submitting}>
        {submitting ? <Loader2 className="animate-spin" aria-hidden="true" /> : null}
        {submitting ? 'Creating your account…' : 'Create account'}
      </Button>
    </form>
  )
}
