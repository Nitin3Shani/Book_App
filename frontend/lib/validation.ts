import { z } from 'zod'

const emailField = z
  .string()
  .trim()
  .min(1, 'Enter your email address.')
  .max(255, 'Email must be 255 characters or fewer.')
  .email('Enter a valid email address.')

const passwordField = z
  .string()
  .min(8, 'Password must be at least 8 characters.')
  .max(128, 'Password must be 128 characters or fewer.')

export const loginPayloadSchema = z.object({
  email: emailField,
  password: passwordField,
})

export const signupPayloadSchema = z.object({
  username: z
    .string()
    .trim()
    .min(3, 'Username must be at least 3 characters.')
    .max(50, 'Username must be 50 characters or fewer.'),
  email: emailField,
  password: passwordField,
  first_name: z.string().trim().min(1, 'Enter your first name.').max(50, 'First name must be 50 characters or fewer.'),
  last_name: z.string().trim().min(1, 'Enter your last name.').max(50, 'Last name must be 50 characters or fewer.'),
})

export const passwordResetRequestSchema = z.object({
  email: emailField,
})

export const passwordResetConfirmSchema = z
  .object({
    new_password: passwordField,
    confirm_new_password: z.string().min(1, 'Confirm your new password.'),
  })
  .superRefine((value, ctx) => {
    if (value.new_password !== value.confirm_new_password) {
      ctx.addIssue({
        code: 'custom',
        path: ['confirm_new_password'],
        message: 'Passwords do not match.',
      })
    }
  })

const titleField = z.string().trim().min(1, 'Enter a title.').max(200, 'Title must be 200 characters or fewer.')
const authorField = z.string().trim().min(1, 'Enter an author.').max(100, 'Author must be 100 characters or fewer.')
const publisherField = z
  .string()
  .trim()
  .min(1, 'Enter a publisher.')
  .max(100, 'Publisher must be 100 characters or fewer.')
const languageField = z
  .string()
  .trim()
  .min(1, 'Enter a language.')
  .max(50, 'Language must be 50 characters or fewer.')
const priceField = z
  .string()
  .trim()
  .regex(/^\d{1,8}(\.\d{1,2})?$/, 'Enter a price like 12.50 (up to two decimal places).')

export const bookPayloadSchema = z.object({
  title: titleField,
  author: authorField,
  publisher: publisherField,
  publish_date: z
    .string()
    .trim()
    .regex(/^\d{4}-\d{2}-\d{2}$/, 'Choose a publication date.')
    .refine((value) => !Number.isNaN(Date.parse(`${value}T00:00:00Z`)), 'Choose a valid publication date.'),
  price: priceField,
  language: languageField,
})

export const bookUpdateSchema = z
  .object({
    title: titleField,
    author: authorField,
    publisher: publisherField,
    price: priceField,
    language: languageField,
  })
  .partial()
  .refine((value) => Object.keys(value).length > 0, { message: 'Nothing to update.' })

const ratingField = z
  .number()
  .int('Choose a rating from 1 to 5.')
  .min(1, 'Choose a rating from 1 to 5.')
  .max(5, 'Choose a rating from 1 to 5.')
const reviewTextField = z
  .string()
  .trim()
  .min(1, 'Write a few words about the book.')
  .max(5000, 'Keep your review under 5,000 characters.')

export const reviewPayloadSchema = z.object({
  rating: ratingField,
  review_text: reviewTextField,
})

export const reviewUpdateSchema = z
  .object({
    rating: ratingField,
    review_text: reviewTextField,
  })
  .partial()
  .refine((value) => Object.keys(value).length > 0, { message: 'Nothing to update.' })

export function firstIssueMessage(error: z.ZodError, fallback = 'Check the form and try again.'): string {
  return error.issues[0]?.message ?? fallback
}

export function fieldErrors(error: z.ZodError): Record<string, string> {
  const result: Record<string, string> = {}
  for (const issue of error.issues) {
    const key = issue.path[0]
    if (typeof key === 'string' && !(key in result)) {
      result[key] = issue.message
    }
  }
  return result
}

const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i

export function isUuid(value: string): boolean {
  return UUID_PATTERN.test(value)
}
