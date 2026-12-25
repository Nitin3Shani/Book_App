export type Book = {
  uid: string
  user_uid: string | null
  title: string
  author: string
  publisher: string
  publish_date: string
  price: string | number
  language: string
  created_at: string
  updated_at: string
}

export type Review = {
  uid: string
  book_id: string
  user_id: string
  review_text: string
  rating: number
  created_at: string
}

export type User = {
  uid: string
  username: string
  email: string
  first_name: string
  last_name: string
  role: string
  is_verified: boolean
  created_at: string
  updated_at: string
  books: Book[]
  reviews: Review[]
}

export type SessionUser = {
  uid: string
  email: string
}

export type BookPayload = {
  title: string
  author: string
  publisher: string
  publish_date: string
  price: string
  language: string
}

export type ReviewPayload = {
  rating: number
  review_text: string
}
