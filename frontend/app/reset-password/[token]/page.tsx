import type { Metadata } from 'next'
import { AuthHeading } from '@/components/auth-heading'
import { AuthShell } from '@/components/auth-shell'
import { ResetPasswordForm } from '@/components/auth/reset-password-form'

export const metadata: Metadata = {
  title: 'Choose a new password',
  description: 'Choose a new password for your Bookly account.',
}

export default async function ResetPasswordPage({ params }: { params: Promise<{ token: string }> }) {
  const { token } = await params

  return (
    <AuthShell>
      <AuthHeading
        eyebrow="Account recovery"
        title="Choose a new password"
        description="Pick something at least 8 characters long. Resetting signs out other devices."
      />
      <ResetPasswordForm token={token} />
    </AuthShell>
  )
}
