'use client'

import { useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { useSWRConfig } from 'swr'
import { Loader2 } from 'lucide-react'
import { FormAlert } from '@/components/states'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { TextField } from '@/components/form-field'
import { apiFetch } from '@/lib/api-client'
import { SESSION_KEY } from '@/lib/hooks/use-reader'
import { ApiError } from '@/lib/problems'
import { fieldErrors, loginPayloadSchema } from '@/lib/validation'

type FormProblem = { title: string; detail: string; resolution?: string }

export function LoginForm({ sessionExpired = false }: { sessionExpired?: boolean }) {
  const router = useRouter()
  const { mutate } = useSWRConfig()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [formProblem, setFormProblem] = useState<FormProblem | null>(null)
  const [submitting, setSubmitting] = useState(false)

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFormProblem(null)

    const parsed = loginPayloadSchema.safeParse({ email, password })
    if (!parsed.success) {
      setErrors(fieldErrors(parsed.error))
      return
    }
    setErrors({})
    setSubmitting(true)
    try {
      await apiFetch('/api/auth/login', { method: 'POST', body: parsed.data })
      await mutate(SESSION_KEY)
      router.replace('/library')
    } catch (error) {
      if (error instanceof ApiError) {
        setFormProblem({ title: error.title, detail: error.detail, resolution: error.resolution })
      } else {
        setFormProblem({ title: 'Could not sign in', detail: 'Check your connection and try again.' })
      }
      setSubmitting(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} noValidate aria-busy={submitting} className="flex flex-col gap-5">
      {sessionExpired && !formProblem ? (
        <FormAlert tone="info" title="You were signed out">
          Your session ended, so sign in again to pick up where you left off.
        </FormAlert>
      ) : null}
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
        value={email}
        onChange={(event) => setEmail(event.target.value)}
        error={errors.email}
        required
      />

      <div className="flex flex-col gap-1.5">
        <div className="flex items-center justify-between gap-3">
          <Label htmlFor="password" className="text-sm font-medium">
            Password
          </Label>
          <Link
            href="/forgot-password"
            className="text-xs text-muted-foreground underline-offset-4 hover:text-foreground hover:underline"
          >
            Forgot password?
          </Link>
        </div>
        <Input
          id="password"
          type="password"
          autoComplete="current-password"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          aria-invalid={errors.password ? true : undefined}
          aria-describedby={errors.password ? 'password-error' : undefined}
          className="h-10 bg-card px-3"
          required
        />
        {errors.password ? (
          <p id="password-error" className="text-sm text-destructive">
            {errors.password}
          </p>
        ) : null}
      </div>

      <Button type="submit" size="lg" className="h-10 w-full" disabled={submitting}>
        {submitting ? <Loader2 className="animate-spin" aria-hidden="true" /> : null}
        {submitting ? 'Signing in…' : 'Sign in'}
      </Button>
    </form>
  )
}
