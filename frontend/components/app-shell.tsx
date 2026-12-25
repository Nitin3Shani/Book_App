'use client'

import { useState } from 'react'
import Link from 'next/link'
import { usePathname, useRouter } from 'next/navigation'
import { Loader2, LogOut, MailCheck, UserRound } from 'lucide-react'
import { ThemeToggle } from '@/components/theme-toggle'
import { ErrorState } from '@/components/states'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
  DropdownMenuGroup,
} from '@/components/ui/dropdown-menu'
import { Skeleton } from '@/components/ui/skeleton'
import { fullName, initials } from '@/lib/format'
import { useSession } from '@/lib/hooks/use-reader'
import { useSignOut } from '@/lib/hooks/use-sign-out'
import type { User } from '@/lib/types'
import { cn } from '@/lib/utils'

const NAV_ITEMS = [
  { href: '/library', label: 'Library' },
  { href: '/my-books', label: 'My books' },
  { href: '/profile', label: 'Profile' },
]

function Brand() {
  return (
    <Link href="/library" className="flex shrink-0 items-end gap-1.5">
      <span className="font-serif text-[1.7rem] italic leading-none tracking-tight">Bookly</span>
      <span className="mb-1 size-1.5 rounded-[1px] bg-stamp" aria-hidden="true" />
    </Link>
  )
}

function UserMenu({ user }: { user: User }) {
  const router = useRouter()
  const { signOut, signingOut } = useSignOut()
  const name = fullName(user.first_name, user.last_name) || user.username

  return (
    <DropdownMenu>
      <DropdownMenuTrigger
        aria-label={`Account menu for ${name}`}
        className="ml-1 flex size-8 shrink-0 items-center justify-center rounded-full bg-primary text-xs font-semibold text-primary-foreground outline-none ring-offset-2 ring-offset-background transition-shadow hover:ring-2 hover:ring-ring focus-visible:ring-2 focus-visible:ring-ring"
      >
        {initials(user.first_name, user.last_name)}
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-60">
      <DropdownMenuGroup>
          <DropdownMenuLabel className="flex flex-col gap-0.5 px-2 py-1.5">
            <span className="text-sm font-medium text-foreground">{name}</span>
            <span className="text-xs font-normal text-muted-foreground">@{user.username}</span>
          </DropdownMenuLabel>
        </DropdownMenuGroup>
        <DropdownMenuSeparator />
        <DropdownMenuItem className="sm:hidden" onClick={() => router.push('/library')}>
          Library
        </DropdownMenuItem>
        <DropdownMenuItem className="sm:hidden" onClick={() => router.push('/my-books')}>
          My books
        </DropdownMenuItem>
        <DropdownMenuItem onClick={() => router.push('/profile')}>
          <UserRound aria-hidden="true" />
          Profile
        </DropdownMenuItem>
        <DropdownMenuSeparator />
        <DropdownMenuItem variant="destructive" disabled={signingOut} onClick={signOut}>
          {signingOut ? <Loader2 className="animate-spin" aria-hidden="true" /> : <LogOut aria-hidden="true" />}
          Sign out
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}

function SiteHeader({ user }: { user: User }) {
  const pathname = usePathname()

  return (
    <header className="sticky top-0 z-40 border-b border-border/80 bg-background/85 backdrop-blur supports-[backdrop-filter]:bg-background/70">
      <div className="mx-auto flex h-16 max-w-6xl items-center gap-6 px-5 sm:px-8">
        <Brand />
        <nav aria-label="Main" className="hidden items-center gap-0.5 sm:flex">
          {NAV_ITEMS.map((item) => {
            const active = pathname === item.href || pathname.startsWith(`${item.href}/`)
            return (
              <Link
                key={item.href}
                href={item.href}
                aria-current={active ? 'page' : undefined}
                className={cn(
                  'rounded-md px-3 py-1.5 text-sm transition-colors',
                  active
                    ? 'bg-secondary font-medium text-secondary-foreground'
                    : 'text-muted-foreground hover:bg-muted hover:text-foreground',
                )}
              >
                {item.label}
              </Link>
            )
          })}
        </nav>
        <div className="ml-auto flex items-center gap-1">
          <ThemeToggle />
          <UserMenu user={user} />
        </div>
      </div>
    </header>
  )
}

function VerifyNotice() {
  const { signOut, signingOut } = useSignOut()

  return (
    <main className="mx-auto flex min-h-dvh w-full max-w-lg flex-col items-center justify-center gap-4 px-6 text-center">
      <span className="flex size-12 items-center justify-center rounded-full bg-primary/10 text-primary">
        <MailCheck className="size-6" aria-hidden="true" />
      </span>
      <p className="text-xs font-medium uppercase tracking-[0.2em] text-muted-foreground">One more step</p>
      <h1 className="font-serif text-3xl text-balance sm:text-4xl">Verify your email address</h1>
      <p className="text-base leading-relaxed text-muted-foreground">
        We emailed you a verification link. Open it to finish setting up your account, then come back and sign in.
      </p>
      <p className="text-sm leading-relaxed text-muted-foreground">
        Links expire after 60 minutes. The current API does not include a resend endpoint yet.
      </p>
      <Button variant="outline" className="mt-2" onClick={signOut} disabled={signingOut}>
        {signingOut ? <Loader2 className="animate-spin" aria-hidden="true" /> : <LogOut aria-hidden="true" />}
        Sign out
      </Button>
    </main>
  )
}

function ShellSkeleton() {
  return (
    <div className="min-h-dvh">
      <div className="h-16 border-b border-border/80" />
      <div className="mx-auto flex max-w-6xl flex-col gap-4 px-5 py-12 sm:px-8">
        <Skeleton className="h-3.5 w-24" />
        <Skeleton className="h-12 w-56" />
        <div className="mt-6 grid grid-cols-2 gap-6 sm:grid-cols-3 lg:grid-cols-4">
          {Array.from({ length: 4 }).map((_, index) => (
            <div key={index} className="flex flex-col gap-3">
              <Skeleton className="aspect-[2/3] w-full rounded-[3px]" />
              <Skeleton className="h-4 w-4/5" />
              <Skeleton className="h-3.5 w-2/5" />
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, error, isLoading, mutate } = useSession()

  if (isLoading && !user) return <ShellSkeleton />
  if (error?.code === 'ACCOUNT_NOT_VERIFIED') return <VerifyNotice />
  if (!user) {
    return (
      <main className="mx-auto flex min-h-dvh w-full max-w-lg items-center justify-center px-6">
        <ErrorState error={error} onRetry={() => mutate()} />
      </main>
    )
  }

  return (
    <div className="flex min-h-dvh flex-col">
      <SiteHeader user={user} />
      <main className="mx-auto w-full max-w-6xl flex-1 px-5 pt-8 pb-20 sm:px-8 sm:pt-12">{children}</main>
      <footer className="border-t border-border/70 py-6 text-center text-xs text-muted-foreground">
        Bookly · a quiet ledger for your reading life
      </footer>
    </div>
  )
}
