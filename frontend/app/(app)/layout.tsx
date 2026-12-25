import { cookies } from 'next/headers'
import { redirect } from 'next/navigation'
import { AppShell } from '@/components/app-shell'
import { REFRESH_COOKIE } from '@/lib/cookie-names'

export default async function ReaderLayout({ children }: { children: React.ReactNode }) {
  const cookieStore = await cookies()
  if (!cookieStore.has(REFRESH_COOKIE)) {
    redirect('/login')
  }
  return <AppShell>{children}</AppShell>
}
