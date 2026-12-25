import type { Metadata } from 'next'
import Link from 'next/link'
import { AuthHeading } from '@/components/auth-heading'
import { AuthShell } from '@/components/auth-shell'
import { SignupForm } from '@/components/auth/signup-form'

export const metadata: Metadata = {
  title: 'Create an account',
  description: 'Create a Bookly account to catalogue the books you own and review them.',
}

export default function SignupPage() {
  return (
    <AuthShell>
      <AuthHeading
        eyebrow="Start a ledger"
        title="Create your account"
        description="One account for your shelves, your ratings and the notes you write afterwards."
      />
      <SignupForm />
      <p className="mt-6 text-sm text-muted-foreground">
        Already have an account?{' '}
        <Link href="/login" className="font-medium text-foreground underline underline-offset-4 hover:text-primary">
          Sign in
        </Link>
      </p>
    </AuthShell>
  )
}
