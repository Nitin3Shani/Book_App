# Bookly

Bookly is a book review web app made of two parts in one repository:

- **`src/` — REST API** built with FastAPI, async SQLAlchemy 2, PostgreSQL, Redis and Celery.
- **`frontend/` — reader app** built with Next.js 16 (App Router), React 19, Tailwind CSS v4 and shadcn/ui.

Readers can create an account, verify their email, sign in, browse the library, add and manage their own books, and post ratings and reviews.

---

## Features

- **Accounts** — sign up, email verification, login, logout, forgot/reset password, JWT access + refresh tokens.
- **Books** — list all books, view a book, add a book, edit or delete books you own, list your own books.
- **Reviews** — a 1–5 rating and written review on any book, with add / edit / delete.
- **Security** — hashed passwords, rotating single-use refresh tokens, session revocation, Redis-backed rate limiting on auth endpoints, role-based access checks, and a cookie-based BFF so the browser never sees a JWT.
- **Frontend** — responsive reader UI with dark mode, average ratings, review summaries and profile stats.

---

## Architecture

```
Browser ── same-origin fetch ──▶ Next.js BFF (frontend/app/api/*) ──▶ FastAPI (/api/v1)
   ▲                                    │                               │
   └── httpOnly cookies only ───────────┘      PostgreSQL (asyncpg) ◀───┤
                                              Redis (rate limits, ◀────┤
                                              token rotation)           │
                                              Celery worker ◀───────────┘
                                                    │
                                                    ▼
                                              SMTP (verification / reset emails)
```

The browser only talks to Next.js. The BFF routes in `frontend/app/api/` store the access and refresh tokens in `httpOnly`, `SameSite=Lax` cookies and forward validated requests to the FastAPI API. See [`frontend/README.md`](frontend/README.md) for the full CSRF, cookie and token-refresh design.

---

## Project layout

```
.
├── src/
│   ├── __init__.py          # FastAPI app, router wiring, CORS / TrustedHost middleware
│   ├── config.py            # Pydantic settings + SQLAlchemy Base
│   ├── middleware.py        # Request logging middleware
│   ├── errors.py            # Problem-details style error handling
│   ├── mail.py              # FastAPI-Mail config and message builder
│   ├── celery_tasks.py      # Celery app and send_mail task
│   ├── auth/                # Signup, verification, login, refresh, logout, password reset
│   ├── Book/                # Books CRUD + ownership rules
│   ├── reviews/             # Reviews CRUD
│   ├── db/                  # Async engine/session, Redis client, SQLAlchemy models
│   ├── templates/email.html # Verification / reset email template
│   └── tests/               # pytest unit and integration tests
├── migrations/              # Alembic migrations
├── frontend/                # Next.js 16 reader app (own README)
├── .github/workflows/       # CI: Postgres service + pytest + coverage
├── alembic.ini
├── pytest.ini
└── requirements.txt / requirements-dev.txt
```

---

## Getting started

### Prerequisites

- Python 3.14 (the version used in CI)
- PostgreSQL
- Redis
- Node.js 20+ and pnpm (for the frontend)

### 1. Backend API

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create a `.env` file in the repository root (it is git-ignored):

```env
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/bookly
JWT_SECRET=replace-with-a-long-random-secret
JWT_ALGORITHM=HS256
DOMAIN=localhost
FRONTEND_URL=http://localhost:3000
REDIS_URL=redis://localhost:6379/0

# SMTP (used by Celery to send verification and reset emails)
MAIL_USERNAME=
MAIL_PASSWORD=
MAIL_FROM=
MAIL_SERVER=
MAIL_PORT=587
MAIL_FROM_NAME=Bookly
MAIL_STARTTLS=true
MAIL_SSL_TLS=false
USE_CREDENTIALS=true
VALIDATE_CERTS=true
```

| Variable | Required | Description |
| --- | --- | --- |
| `DATABASE_URL` | Yes | Async SQLAlchemy URL, e.g. `postgresql+asyncpg://…` |
| `JWT_SECRET` | Yes | Signing secret for access and refresh tokens |
| `JWT_ALGORITHM` | Yes | JWT signing algorithm (e.g. `HS256`) |
| `DOMAIN` | Yes | Domain allowed by `TrustedHostMiddleware` |
| `FRONTEND_URL` | No | Base URL used to build verification and reset links (default `http://localhost:3000`) |
| `REDIS_URL` | No | Redis URL used for rate limits and token rotation (default `redis://localhost:6379/0`) |
| `MAIL_*` | For email | SMTP credentials and options for FastAPI-Mail |

Apply migrations and start the API:

```bash
python -m alembic upgrade head
uvicorn src:app --reload --port 8000
```

Interactive API docs: <http://localhost:8000/docs>

Start the Celery worker that delivers verification and password-reset emails (requires Redis):

```bash
celery -A src.celery_tasks.c_app worker --loglevel=info
```

### 2. Frontend

```bash
cd frontend
pnpm install
cp .env.example .env.local   # then set BACKEND_URL
pnpm dev                     # http://localhost:3000
```

| Variable | Description |
| --- | --- |
| `BACKEND_URL` | Origin of the FastAPI service, e.g. `http://localhost:8000`. Server-only — do not prefix with `NEXT_PUBLIC_`. |

The BFF appends `/api/v1` to `BACKEND_URL`. Make sure the API's `DOMAIN` / TrustedHost list accepts the host the frontend uses.

---

## API reference

All routes are mounted under `/api/v1`.

### Users (`/api/v1/users`)

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/signup` | Create an account and send a verification email |
| `GET` | `/verify/{token}` | Verify an email address |
| `POST` | `/login` | Return access and refresh tokens |
| `GET` | `/refresh_token` | Rotate the refresh token and issue a new access token |
| `GET` | `/me` | Current user with their books and reviews |
| `POST` | `/logout` | Revoke the current session |
| `POST` | `/password-reset-request` | Send a password reset email |
| `POST` | `/password-reset-confirm/{token}` | Set a new password |

### Books (`/api/v1/books`)

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/` | List all books |
| `GET` | `/my-books` | List books owned by the current user |
| `POST` | `/` | Add a book |
| `GET` | `/{book_uid}` | Get a book |
| `PATCH` | `/{book_uid}` | Update a book (owner or admin) |
| `DELETE` | `/{book_uid}` | Delete a book (owner or admin) |

### Reviews (`/api/v1/reviews`)

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/` | List all reviews |
| `GET` | `/books/{book_uid}` | List reviews for a book |
| `POST` | `/books/{book_uid}` | Add a review for a book |
| `GET` | `/{review_uid}` | Get a review |
| `PATCH` | `/{review_uid}` | Update a review (author or admin) |
| `DELETE` | `/{review_uid}` | Delete a review (author or admin) |

Books and reviews require an authenticated user with the `user` or `admin` role.

---

## Data model

- **User** — `uid`, `username`, `email`, `password_hash`, `first_name`, `last_name`, `role`, `token_version`, `is_verified`, timestamps.
- **Book** — `uid`, `user_uid` (owner, cascade delete), `title`, `author`, `publisher`, `publish_date`, `price`, `language`, timestamps.
- **Review** — `uid`, `book_id`, `user_id`, `review_text`, `rating`, `created_at`.

Schema changes are managed with Alembic:

```bash
python -m alembic revision --autogenerate -m "describe change"
python -m alembic upgrade head
```

---

## Testing

```bash
pip install -r requirements-dev.txt
python -m pytest
```

With coverage (as CI runs it):

```bash
python -m pytest --cov=src --cov-branch
```

GitHub Actions (`.github/workflows/tests.yml`) spins up PostgreSQL 18, runs migrations and the test suite with branch coverage on every push and pull request. Some tests use a real database via `TEST_DATABASE_URL`.

---

## Deployment

1. **API** — deploy the FastAPI app (`uvicorn src:app --host 0.0.0.0 --port $PORT`) with a managed PostgreSQL database, Redis and a Celery worker. Set `DATABASE_URL`, `JWT_SECRET`, `JWT_ALGORITHM`, `DOMAIN`, `FRONTEND_URL`, `REDIS_URL` and `MAIL_*`, then run `alembic upgrade head`.
2. **Frontend** — deploy `frontend/` to Vercel and set `BACKEND_URL` for Production, Preview and Development.
3. Set `FRONTEND_URL` on the API to the frontend's public URL so email links open the correct `/verify/[token]` and `/reset-password/[token]` pages.

Email links currently point at frontend routes once the patch in `frontend/patches/0001-build-email-links-from-frontend-url.patch` is applied to the API checkout (see `frontend/README.md` for the `git am` steps).

---

## License

No license file is included in this repository.
