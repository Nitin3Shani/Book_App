import type { Metadata } from 'next'
import { BookDetailView } from '@/components/book-detail-view'

export const metadata: Metadata = {
  title: 'Book',
  description: 'Details, ratings and reviews for a book on Bookly.',
}

export default async function BookPage({ params }: { params: Promise<{ uid: string }> }) {
  const { uid } = await params
  return <BookDetailView uid={uid} />
}
