import type { Metadata } from 'next'
import { LibraryView } from '@/components/library-view'

export const metadata: Metadata = {
  title: 'Library',
  description: 'Every book on your Bookly shelves, with their ratings and reviews.',
}

export default function LibraryPage() {
  return <LibraryView />
}
