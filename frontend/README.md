# Bookly — reader frontend

A Next.js 16 frontend for the Bookly FastAPI service. It lives in its own repository and talks to the API only
through a small backend-for-frontend (BFF): the browser never sees a JWT, and all tokens stay in `httpOnly` cookies.

## What is included

- **Reader core**
  - Library: every book on the shelves, with average rating and review count.
  - Book page: details, rating summary, reviews, and a form to post your own.
  - Add / edit / delete a book (owner only — the API enforces the same rule).
  - My books: the books you added, with edit and delete actions.
  - Profile: your details, books added, reviews written and average rating given.
- **Accounts**: sign up → verify email → sign in, forgot password, reset password, sign out.
- **Dark mode**: system-aware, toggle in the header and on auth pages.

## How it is put together

```
Browser ── same-origin fetch ──▶ Next.js BFF (/api/*) ──▶ FastAPI (BACKEND_URL + /api/v1)
   ▲                                   │
   └── httpOnly cookies only ──────────┘
```

| BFF route | Purpose |
| --- | --- |
| `POST /api/auth/signup`, `login`, `logout`, `refresh` | Credential flows; sets/clears cookies. |
| `GET /api/auth/session` | Proxies `GET /users/me`. |
| `POST /api/auth/password-reset-request`, `password-reset-confirm` | Proxies the reset endpoints. |
| `/api/books`, `/api/books/mine`, `/api/books/[uid]` | Proxies `/books` CRUD with zod validation. |
| `/api/reviews`, `/api/reviews/book/[uid]`, `/api/reviews/[uid]` | Proxies `/reviews` CRUD with zod validation. |

Pages `/verify/[token]` and `/reset-password/[token]` match the links the backend emails once the patch in
`patches/0001-build-email-links-from-frontend-url.patch` is applied to the API. Apply it on a branch of the API
repo — never straight onto the deployed branch:

```bash
cd ../bookly-backend                 # your FastAPI checkout
git checkout -b feat/frontend-email-links
git am < ../bookly-frontend/patches/0001-build-email-links-from-frontend-url.patch
```

## Security model

### Cookies

| Cookie | Contents | Flags | Lifetime |
| --- | --- | --- | --- |
| `bookly_access` | access JWT | `HttpOnly`, `SameSite=Lax`, `Secure` in production, `Path=/` | 30 min |
| `bookly_refresh` | refresh JWT | `HttpOnly`, `SameSite=Lax`, `Secure` in production, `Path=/` | 7 days |
| `bookly_csrf` | random 256-bit token (readable by JS on purpose) | `SameSite=Lax`, `Secure` in production, `Path=/` | 7 days |

Tokens are never returned in JSON bodies or exposed to client JS. The BFF strips upstream tokens from every
response.

### CSRF

Layered, and every mutation must pass all of it:

1. `SameSite=Lax` on the session cookies, so cross-site `POST`/`PATCH`/`DELETE` requests do not carry them.
2. **Double-submit token**: `bookly_csrf` cookie must equal the `x-csrf-token` header, compared with
   `crypto.timingSafeEqual`. The client reads the cookie and attaches the header in `lib/api-client.ts`.
3. **Origin check**: if an `Origin` header is present on a mutation, its host must match the request host
   (`x-forwarded-host` or `host`).
4. Login, signup and the two reset endpoints have no ambient session to protect, so they check Origin only.
   `refresh` and `logout` do require the CSRF token.

### Refresh and rotation

The backend rotates refresh tokens and allows each one to be used **once**; a replay ends the session. That makes
concurrent refreshes the dangerous case, so two layers serialize them:

- **In the browser** (`lib/api-client.ts`): `apiFetch` reacts to a `401` from a data route by calling
  `refreshSession()` and retrying once. `refreshSession()` shares one in-flight promise per tab and wraps the
  refresh call in `navigator.locks.request('bookly-session-refresh', …)`, which serializes the refresh across
  tabs of the same browser profile. The next tab to get the lock rotates the already-rotated token, which is
  valid, so there is never a replay from this browser.
- **Inside one server instance** (`lib/server/refresh.ts`): concurrent refreshes carrying the same refresh token
  share a single upstream call, so a second request on the same instance cannot replay a consumed token.

**Across multiple instances:** the BFF is stateless, so the in-process map does not span serverless instances.
Correctness comes from the browser lock above — one browser profile has exactly one refresh in flight at a
time, and each login creates its own session, so two instances never refresh the *same* token concurrently in
normal use. What is not covered is a client that bypasses the UI (hand-crafted requests) or a browser without
Web Locks (very old); in those cases a racing refresh can be rejected and that tab is signed out. If you want a
hard guarantee that does not depend on client behavior, add a shared session store (for example Upstash Redis):
store `{sid, access, refresh}` under a server-side session id cookie, and take a short `SET NX` refresh lease
before rotating; losers poll the record for the new tokens. This frontend was intentionally kept stateless, so
that is the upgrade path rather than something wired in today.

Failure handling:

- Upstream rejects the refresh (`401`/`403`) → cookies are cleared and the client is sent to `/login?expired=1`.
- Upstream is unreachable (`5xx`/timeout, e.g. Render waking up) → cookies are **kept**, the BFF returns `503`
  and the UI shows a retry state instead of signing you out. Server-side calls time out after 25 s.

### Other belts

- `next.config.mjs` sets `X-Content-Type-Options`, `Referrer-Policy`, HSTS, `X-Frame-Options: DENY`,
  `Permissions-Policy`, and a `Content-Security-Policy-Report-Only` starter policy (tighten it, then enforce it).
- All BFF responses are `Cache-Control: no-store`.
- Request bodies are validated with zod before they reach the API; upstream problems (`application/problem+json`)
  are normalized into `{ error_code, title, detail, resolution }`.
- `.env*` is git-ignored except `.env.example`.

## Run locally

Requirements: Node.js 20+ and pnpm, plus a reachable Bookly API.

```bash
pnpm install
cp .env.example .env.local     # then set BACKEND_URL below
pnpm dev                       # http://localhost:3000
```

`.env.local` (never commit it):

```
BACKEND_URL=http://localhost:8000        # FastAPI origin; the BFF appends /api/v1
```

On the API side, run it with:

```
FRONTEND_URL=http://localhost:3000       # default in the patched config
```

The API's `TrustedHostMiddleware` must allow the host you call it by; no CORS change is needed because the
browser only talks to Next.js.

## Deploy

1. Publish this project from v0 (or push it to GitHub and import it in Vercel).
2. Set `BACKEND_URL` in Vercel → Project → Settings → Environment Variables for Production, Preview and
   Development (e.g. `https://bookish-tbs7.onrender.com`). It is server-only; do not prefix it with
   `NEXT_PUBLIC_`.
3. Deploy the backend from the patched branch and set `FRONTEND_URL` there to your Vercel production URL
   (e.g. `https://bookly.example.com`). If you also want preview deployments to receive working links, point
   `FRONTEND_URL` at the preview URL you are testing — it is a single value.
4. Sign up on the deployed site, open the verification email (it now links to
   `https://<frontend>/verify/<token>`), then sign in.

## Notes on the API contract

- `ReviewModel` has no author name, so other readers' reviews are labelled `Reader XXXX` (last four hex digits of
  the `user_id`); your own reviews show your name.
- `BookUpdate` does not accept `publish_date`, so edit mode shows it read-only.
- There is no resend-verification endpoint yet; the unverified screen says so.
- `price` has no currency in the API, so it is shown as a number without a symbol.
- Expired or invalid verification links and reset links are handled on the frontend pages with an option to
  request a new reset link.
