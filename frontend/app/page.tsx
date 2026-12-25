import { cookies } from 'next/headers'
import { redirect } from 'next/navigation'
import { REFRESH_COOKIE } from '@/lib/cookie-names'

export default async function HomePage() {
  const cookieStore = await cookies()
  redirect(cookieStore.has(REFRESH_COOKIE) ? '/library' : '/login')
}
