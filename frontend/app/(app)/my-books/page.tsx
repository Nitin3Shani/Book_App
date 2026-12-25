import type { Metadata } from 'next'
import { MyBooksView } from '@/components/my-books-view'

export const metadata: Metadata = {
  title: 'My books',
  description: 'The books you added to Bookly, ready to edit or remove.',
}

export default function MyBooksPage() {
  return <MyBooksView />
}
