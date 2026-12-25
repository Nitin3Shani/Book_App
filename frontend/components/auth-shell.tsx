import Link from 'next/link'
import { ThemeToggle } from '@/components/theme-toggle'

const NOTES = [
  { term: 'Shelve', detail: 'Catalogue the books you own.' },
  { term: 'Rate', detail: 'Stamp each one out of five.' },
  { term: 'Remember', detail: 'Leave yourself a note for later.' },
]

export function AuthShell({ children }: { children: React.ReactNode }) {
  return (
    <div className="grid min-h-dvh lg:grid-cols-[minmax(0,0.95fr)_minmax(0,1.05fr)]">
      <aside className="relative hidden flex-col justify-between overflow-hidden bg-primary p-10 text-primary-foreground lg:flex xl:p-14">
        <div
          className="pointer-events-none absolute inset-5 rounded-sm border border-primary-foreground/20"
          aria-hidden="true"
        />
        <div className="relative flex items-end gap-2">
          <span className="font-serif text-3xl italic leading-none">Bookly</span>
          <span className="mb-1 size-1.5 rounded-[1px] bg-stamp" aria-hidden="true" />
        </div>
        <div className="relative max-w-md">
          <p className="text-xs font-medium uppercase tracking-[0.28em] text-primary-foreground/65">Ex libris</p>
          <p className="mt-4 font-serif text-4xl leading-[1.12] text-balance xl:text-[3rem]">
            A quiet ledger for the books you keep.
          </p>
          <p className="mt-6 max-w-sm text-base leading-relaxed text-primary-foreground/75">
            Catalogue what is on your shelves, stamp it with a rating, and leave a note for the next time you pull it
            down.
          </p>
        </div>
        <dl className="relative grid grid-cols-3 gap-6 border-t border-primary-foreground/20 pt-6">
          {NOTES.map((note) => (
            <div key={note.term}>
              <dt className="font-serif text-lg italic">{note.term}</dt>
              <dd className="mt-1 text-sm leading-relaxed text-primary-foreground/70">{note.detail}</dd>
            </div>
          ))}
        </dl>
      </aside>

      <main className="flex flex-col px-5 py-6 sm:px-10 sm:py-8">
        <div className="flex items-center justify-between">
          <Link href="/login" className="flex items-end gap-1.5 lg:hidden">
            <span className="font-serif text-2xl italic leading-none tracking-tight">Bookly</span>
            <span className="mb-1 size-1.5 rounded-[1px] bg-stamp" aria-hidden="true" />
          </Link>
          <div className="ml-auto">
            <ThemeToggle />
          </div>
        </div>
        <div className="mx-auto flex w-full max-w-sm flex-1 flex-col justify-center py-10">{children}</div>
      </main>
    </div>
  )
}
