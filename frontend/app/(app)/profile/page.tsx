import type { Metadata } from 'next'
import { ProfileView } from '@/components/profile-view'

export const metadata: Metadata = {
  title: 'Profile',
  description: 'Your Bookly account, the books you added and the reviews you wrote.',
}

export default function ProfilePage() {
  return <ProfileView />
}
