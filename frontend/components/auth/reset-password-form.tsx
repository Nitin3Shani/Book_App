'use client'

import { useState } from 'react'
import Link from 'next/link'
import { Loader2 } from 'lucide-react'
import { TextField } from '@/components/form-field'
import { FormAlert } from '@/components/states'
import { Button, buttonVariants } from '@/components/ui/button'
import { apiFetch } from '@/lib/api-client'
import { ApiError } from '@/lib/problems'
import { cn } from '@/lib/utils'
import { fieldErrors, passwordResetConfirmSchema } from '@/lib/validation'

type FormProblem = { title: string; detail: string; resolution?: string }

export function ResetPasswordForm({ token }: { token: string }) {
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [formProblem, setFormProblem] = useState<FormProblem | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [done, setDone] = useState<string | null>(null)
  const [linkInvalid, setLinkInvalid] = useState(false)

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFormProblem(null)

    const parsed = passwordResetConfirmSchema.safeParse({
      new_password: newPassword,
      confirm_new_password: confirmPassword,
    })
    if (!parsed.success) {
      setErrors(fieldErrors(parsed.error))
      return
    }
    setErrors({})
    setSubmitting(true)
    try {
      const result = await apiFetch<{ message: string }>('/api/auth/password-reset-confirm', {
        method: 'POST',
        body: { token, ...parsed.data },
      })
      setDone(result.message)
    } catch (problem) {
      if (problem instanceof ApiError) {
        if (problem.code === 'INVALID_TOKEN') setLinkInvalid(true)
        setFormProblem({ title: problem.title, detail: problem.detail, resolution: problem.resolution })
      } else {
        setFormProblem({ title: 'Could not reset your password', detail: 'Check your connection and try again.' })
      }
    } finally {
      setSubmitting(false)
    }
  }

  if (done) {
    return (
      <div className="flex flex-col items-start gap-4">
        <h2 className="font-serif text-2xl leading-tight text-balance sm:text-3xl">Password updated</h2>
        <FormAlert tone="success" title="You can sign in now">
          {done} For safety, any earlier sessions on other devices were signed out.
        </FormAlert>
        <Link href="/login" className={cn(buttonVariants({ size: 'lg' }), 'mt-2 h-10 w-full')}>
          Sign in
        </Link>
      </div>
    )
  }

  if (linkInvalid) {
    return (
      <div className="flex flex-col items-start gap-4">
        <h2 className="font-serif text-2xl leading-tight text-balance sm:text-3xl">This link has expired</h2>
        <p className="text-base leading-relaxed text-muted-foreground">
          Password reset links are single-use and time-limited. Request a fresh one and it will arrive in your inbox.
        </p>
        <Link href="/forgot-password" className={cn(buttonVariants({ size: 'lg' }), 'mt-2 h-10 w-full')}>
          Request a new link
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
        id="new_password"
        label="New password"
        type="password"
        autoComplete="new-password"
        hint="At least 8 characters."
        value={newPassword}
        onChange={(event) => setNewPassword(event.target.value)}
        error={errors.new_password}
        required
      />

      <TextField
        id="confirm_new_password"
        label="Confirm new password"
        type="password"
        autoComplete="new-password"
        value={confirmPassword}
        onChange={(event) => setConfirmPassword(event.target.value)}
        error={errors.confirm_new_password}
        required
      />

      <Button type="submit" size="lg" className="h-10 w-full" disabled={submitting}>
        {submitting ? <Loader2 className="animate-spin" aria-hidden="true" /> : null}
        {submitting ? 'Updating password…' : 'Update password'}
      </Button>
    </form>
  )
}
