import type { Metadata } from 'next'
import Link from 'next/link'
import { ArrowLeft } from 'lucide-react'
import { BookForm } from '@/components/book-form'
import { PageHeader } from '@/components/states'

export const metadata: Metadata = {
  title: 'Add a book',
  description: 'Add a book you own to your Bookly library.',
}

export default function NewBookPage() {
  return (
    <>
      <Link
        href="/library"
        className="inline-flex items-center gap-1.5 text-sm text-muted-foreground transition-colors hover:text-foreground"
      >
        <ArrowLeft className="size-4" aria-hidden="true" />
        Library
      </Link>
      <div className="mt-6">
        <PageHeader
          eyebrow="New arrival"
          title="Add a book"
          description="Tell Bookly what is on your shelf. It gets its own plate, and readers can start leaving notes straight away."
        />
        <BookForm />
      </div>
    </>
  )
}
