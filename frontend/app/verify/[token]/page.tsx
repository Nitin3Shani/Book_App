import type { Metadata } from 'next'
import Link from 'next/link'
import { CircleAlert, CircleCheck, CircleX } from 'lucide-react'
import { AuthShell } from '@/components/auth-shell'
import { buttonVariants } from '@/components/ui/button'
import { callBackend } from '@/lib/server/backend'
import { cn } from '@/lib/utils'

export const metadata: Metadata = {
  title: 'Verify your email',
  description: 'Confirm the email address on your Bookly account.',
}

export const dynamic = 'force-dynamic'

type VerifyOutcome =
  | { state: 'success'; message: string }
  | { state: 'invalid'; message: string }
  | { state: 'unavailable'; message: string }

async function verifyEmail(token: string): Promise<VerifyOutcome> {
  if (!token || token.length > 2048) {
    return { state: 'invalid', message: 'This verification link is incomplete or malformed.' }
  }

  const result = await callBackend<{ message?: string }>(`/users/verify/${encodeURIComponent(token)}`, {
    method: 'GET',
  })

  if (result.ok) {
    return {
      state: 'success',
      message: result.data?.message ?? 'Email address verified successfully.',
    }
  }

  if (result.status >= 500 || result.problem.error_code === 'BACKEND_URL_MISSING') {
    return {
      state: 'unavailable',
      message:
        'We could not reach the book service to check this link. It may be waking up — wait a moment and reload this page.',
    }
  }

  return {
    state: 'invalid',
    message:
      'This verification link is invalid or has expired. Links are valid for 60 minutes after signup.',
  }
}

const PRESENTATION = {
  success: {
    eyebrow: 'Email verified',
    title: 'You are all set',
    icon: CircleCheck,
    iconClass: 'bg-primary/10 text-primary',
  },
  invalid: {
    eyebrow: 'Link not valid',
    title: 'We could not verify that link',
    icon: CircleX,
    iconClass: 'bg-destructive/10 text-destructive',
  },
  unavailable: {
    eyebrow: 'Service unavailable',
    title: 'The book service did not answer',
    icon: CircleAlert,
    iconClass: 'bg-stamp/15 text-stamp',
  },
} as const

export default async function VerifyEmailPage({ params }: { params: Promise<{ token: string }> }) {
  const { token } = await params
  const outcome = await verifyEmail(token)
  const view = PRESENTATION[outcome.state]
  const Icon = view.icon

  return (
    <AuthShell>
      <div className="flex flex-col items-start gap-4">
        <span className={cn('flex size-12 items-center justify-center rounded-full', view.iconClass)}>
          <Icon className="size-6" aria-hidden="true" />
        </span>
        <p className="text-xs font-medium uppercase tracking-[0.2em] text-muted-foreground">{view.eyebrow}</p>
        <h1 className="font-serif text-3xl leading-[1.1] tracking-tight text-balance sm:text-4xl">{view.title}</h1>
        <p className="text-base leading-relaxed text-muted-foreground" role="status">
          {outcome.message}
        </p>
        {outcome.state === 'success' ? (
          <p className="text-base leading-relaxed text-muted-foreground">
            Sign in to start shelving books, stamping ratings and writing notes.
          </p>
        ) : null}
        <Link href="/login" className={cn(buttonVariants({ size: 'lg' }), 'mt-2 h-10 w-full')}>
          {outcome.state === 'success' ? 'Continue to sign in' : 'Go to sign in'}
        </Link>
        {outcome.state !== 'success' ? (
          <Link
            href="/signup"
            className="text-sm text-muted-foreground underline-offset-4 hover:text-foreground hover:underline"
          >
            Create a new account
          </Link>
        ) : null}
      </div>
    </AuthShell>
  )
}
