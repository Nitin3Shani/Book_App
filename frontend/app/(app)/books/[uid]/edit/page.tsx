import type { Metadata } from 'next'
import { EditBookView } from '@/components/edit-book-view'

export const metadata: Metadata = {
  title: 'Edit book',
  description: 'Update the details of a book you added to Bookly.',
}

export default async function EditBookPage({ params }: { params: Promise<{ uid: string }> }) {
  const { uid } = await params
  return <EditBookView uid={uid} />
}
