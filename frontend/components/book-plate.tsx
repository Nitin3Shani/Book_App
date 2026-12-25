import type { Book } from '@/lib/types'
import { cn } from '@/lib/utils'

const PLATES = [
  { bg: 'bg-plate-ink', fg: 'text-plate-ink-foreground' },
  { bg: 'bg-plate-stamp', fg: 'text-plate-stamp-foreground' },
  { bg: 'bg-plate-sand', fg: 'text-plate-sand-foreground' },
  { bg: 'bg-plate-slate', fg: 'text-plate-slate-foreground' },
] as const

function seedHash(seed: string): number {
  let hash = 0
  for (let index = 0; index < seed.length; index += 1) {
    hash = (hash * 31 + seed.charCodeAt(index)) >>> 0
  }
  return hash
}

type BookPlateProps = {
  book: Pick<Book, 'uid' | 'title' | 'author' | 'publisher'>
  size?: 'sm' | 'md' | 'lg'
  className?: string
  decorative?: boolean
}

export function BookPlate({ book, size = 'md', className, decorative = false }: BookPlateProps) {
  const seed = book.uid || book.title
  const hash = seedHash(seed)
  const plate = PLATES[hash % PLATES.length]
  const edition = 100 + (hash % 900)

  const titleClass =
    size === 'sm'
      ? 'text-[0.8rem] leading-tight line-clamp-3'
      : size === 'lg'
        ? 'text-2xl leading-[1.08] line-clamp-5 sm:text-[2.1rem]'
        : 'text-[1.05rem] leading-[1.12] line-clamp-5'
  const metaClass = size === 'sm' ? 'text-[0.55rem]' : size === 'lg' ? 'text-xs' : 'text-[0.65rem]'

  return (
    <div
      aria-hidden={decorative || undefined}
      className={cn(
        'relative flex aspect-[2/3] w-full flex-col overflow-hidden rounded-[3px] ring-1 ring-black/10',
        'shadow-[0_1px_2px_oklch(0.2_0.02_258/0.18),0_14px_26px_-16px_oklch(0.2_0.02_258/0.45)]',
        plate.bg,
        plate.fg,
        className,
      )}
    >
      <div className="absolute inset-y-0 left-0 w-[6%] bg-black/15" aria-hidden="true" />
      <div className="absolute inset-y-0 left-[6%] w-px bg-white/15" aria-hidden="true" />
      <div className="plate-grain relative flex h-full flex-col p-[8%] pl-[13%]">
        <div className={cn('flex items-center justify-between gap-2 uppercase tracking-[0.16em] opacity-75', metaClass)}>
          <span>Bookly</span>
          <span className="tabular">No. {edition}</span>
        </div>
        <div className="my-[6%] h-px w-full bg-current/25" aria-hidden="true" />
        <p className={cn('font-serif text-balance', titleClass)}>{book.title}</p>
        <div className="mt-auto pt-[8%]">
          <div className="mb-[6%] h-px w-8 bg-current/45" aria-hidden="true" />
          <p className={cn('truncate font-medium', metaClass)}>{book.author}</p>
          <p className={cn('truncate opacity-70', metaClass)}>{book.publisher}</p>
        </div>
      </div>
    </div>
  )
}
