import type { Metadata } from 'next'
import Link from 'next/link'
import { AuthHeading } from '@/components/auth-heading'
import { AuthShell } from '@/components/auth-shell'
import { LoginForm } from '@/components/auth/login-form'

export const metadata: Metadata = {
  title: 'Sign in',
  description: 'Sign in to your Bookly ledger to see your shelves, ratings and notes.',
}

export default async function LoginPage({
  searchParams,
}: {
  searchParams: Promise<{ expired?: string }>
}) {
  const params = await searchParams

  return (
    <AuthShell>
      <AuthHeading
        eyebrow="Welcome back"
        title="Sign in to your ledger"
        description="Pick up your shelves, ratings and notes where you left them."
      />
      <LoginForm sessionExpired={params.expired === '1'} />
      <p className="mt-6 text-sm text-muted-foreground">
        New to Bookly?{' '}
        <Link href="/signup" className="font-medium text-foreground underline underline-offset-4 hover:text-primary">
          Create an account
        </Link>
      </p>
    </AuthShell>
  )
}
