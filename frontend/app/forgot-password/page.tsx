import type { Metadata } from 'next'
import Link from 'next/link'
import { AuthHeading } from '@/components/auth-heading'
import { AuthShell } from '@/components/auth-shell'
import { ForgotPasswordForm } from '@/components/auth/forgot-password-form'

export const metadata: Metadata = {
  title: 'Reset your password',
  description: 'Request a password reset link for your Bookly account.',
}

export default function ForgotPasswordPage() {
  return (
    <AuthShell>
      <AuthHeading
        eyebrow="Account recovery"
        title="Forgot your password?"
        description="Enter the email on your account and we will send a link to choose a new password."
      />
      <ForgotPasswordForm />
      <p className="mt-6 text-sm text-muted-foreground">
        Remembered it?{' '}
        <Link href="/login" className="font-medium text-foreground underline underline-offset-4 hover:text-primary">
          Back to sign in
        </Link>
      </p>
    </AuthShell>
  )
}
