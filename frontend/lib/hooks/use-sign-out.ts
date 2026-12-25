'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { useSWRConfig } from 'swr'
import { apiFetch } from '@/lib/api-client'
import { SESSION_KEY } from './use-reader'

export function useSignOut() {
  const router = useRouter()
  const { mutate } = useSWRConfig()
  const [signingOut, setSigningOut] = useState(false)

  async function signOut() {
    if (signingOut) return
    setSigningOut(true)
    try {
      await apiFetch('/api/auth/logout', { method: 'POST' })
    } catch {
      // Cookies are cleared by the server even when the upstream call fails.
    }
    await mutate(SESSION_KEY, undefined, { revalidate: false })
    router.replace('/login')
    router.refresh()
  }

  return { signOut, signingOut }
}
