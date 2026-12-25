import type { ReactNode } from 'react'
import { AlertCircle, RotateCw } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { isApiError } from '@/lib/problems'
import { cn } from '@/lib/utils'

export function FormAlert({
  tone = 'error',
  title,
  children,
}: {
  tone?: 'error' | 'info' | 'success'
  title: string
  children?: ReactNode
}) {
  return (
    <div
      role={tone === 'error' ? 'alert' : 'status'}
      className={cn(
        'rounded-md border px-4 py-3 text-sm',
        tone === 'error' && 'border-destructive/30 bg-destructive/5',
        tone === 'info' && 'border-primary/25 bg-primary/5',
        tone === 'success' && 'border-primary/30 bg-primary/10',
      )}
    >
      <p className="font-medium text-foreground">{title}</p>
      {children ? <div className="mt-1 leading-relaxed text-muted-foreground">{children}</div> : null}
    </div>
  )
}

function formatWait(seconds: number): string {
  if (seconds < 60) return `${seconds} second${seconds === 1 ? '' : 's'}`
  const minutes = Math.ceil(seconds / 60)
  return `${minutes} minute${minutes === 1 ? '' : 's'}`
}

export function ErrorState({ error, onRetry }: { error?: unknown; onRetry?: () => void }) {
  const apiError = isApiError(error) ? error : null
  const title = apiError?.title ?? 'Something went wrong'
  const detail = apiError?.detail ?? 'We could not load this right now. Check your connection and try again.'
  const resolution = apiError?.resolution

  return (
    <div
      role="alert"
      className="mx-auto flex w-full max-w-md flex-col items-center gap-3 rounded-lg border border-border bg-card px-6 py-10 text-center"
    >
      <span className="flex size-10 items-center justify-center rounded-full bg-destructive/10 text-destructive">
        <AlertCircle className="size-5" aria-hidden="true" />
      </span>
      <h2 className="font-serif text-2xl text-balance">{title}</h2>
      <p className="text-sm leading-relaxed text-muted-foreground">{detail}</p>
      {resolution ? <p className="text-sm leading-relaxed text-muted-foreground">{resolution}</p> : null}
      {apiError?.retryAfter ? (
        <p className="tabular text-xs text-muted-foreground">Try again in about {formatWait(apiError.retryAfter)}.</p>
      ) : null}
      {onRetry ? (
        <Button variant="outline" size="sm" className="mt-2 h-8 px-3" onClick={onRetry}>
          <RotateCw aria-hidden="true" />
          Try again
        </Button>
      ) : null}
    </div>
  )
}

export function EmptyState({
  title,
  children,
  action,
  className,
}: {
  title: string
  children?: ReactNode
  action?: ReactNode
  className?: string
}) {
  return (
    <div
      className={cn(
        'flex flex-col items-center gap-3 rounded-lg border border-dashed border-border bg-card/60 px-6 py-14 text-center',
        className,
      )}
    >
      <h2 className="max-w-sm font-serif text-2xl text-balance">{title}</h2>
      {children ? (
        <div className="max-w-sm text-sm leading-relaxed text-muted-foreground">{children}</div>
      ) : null}
      {action ? <div className="mt-2">{action}</div> : null}
    </div>
  )
}

export function PageHeader({
  eyebrow,
  title,
  description,
  actions,
}: {
  eyebrow: string
  title: string
  description?: ReactNode
  actions?: ReactNode
}) {
  return (
    <div className="mb-8 flex flex-wrap items-end justify-between gap-x-8 gap-y-4">
      <div className="min-w-0">
        <p className="text-xs font-medium uppercase tracking-[0.2em] text-muted-foreground">{eyebrow}</p>
        <h1 className="mt-2 font-serif text-4xl leading-[1.05] tracking-tight text-balance sm:text-5xl">{title}</h1>
        {description ? (
          <p className="mt-3 max-w-xl text-base leading-relaxed text-muted-foreground">{description}</p>
        ) : null}
      </div>
      {actions ? <div className="flex items-center gap-2">{actions}</div> : null}
    </div>
  )
}
