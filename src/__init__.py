from fastapi import FastAPI
from fastapi import status
from src.errors import (
    AccessTokenRequired,
    BooklyException,
    BookNotFound,
    InsufficientPermission,
    InvalidCredentials,
    InvalidToken,
    RefreshTokenRequired,
    UserAlreadyExists,
    UserNotFound,
    create_exception_handler,
)
from src.Book.book import book_router
from src.auth.routers import auth_router
from src.reviews.routes import review_router
from src.db.main import  engine
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    print(f'Serving is starting....')
    yield
    print(f"Server has been stopped....")
    await engine.dispose()

version = 'v1'

app = FastAPI(
    title= 'Bookly',
    description= 'A REST API for a book review web service',
    version= version,
)

app.add_exception_handler(
    BooklyException,
    create_exception_handler(
        status.HTTP_500_INTERNAL_SERVER_ERROR,
        "Internal Server Error",
        "An unexpected application error occurred.",
        "BOOKLY_ERROR",
        "Contact support if the issue persists.",
    ),
)
app.add_exception_handler(
    InvalidToken,
    create_exception_handler(
        status.HTTP_401_UNAUTHORIZED,
        "Invalid token",
        "The token is invalid or has expired.",
        "INVALID_TOKEN",
        "Sign in again to obtain a valid token.",
        {"WWW-Authenticate": "Bearer"},
    ),
)
app.add_exception_handler(
    AccessTokenRequired,
    create_exception_handler(
        status.HTTP_401_UNAUTHORIZED,
        "Access token required",
        "This endpoint requires an access token.",
        "ACCESS_TOKEN_REQUIRED",
        "Use an access token for this endpoint.",
        {"WWW-Authenticate": "Bearer"},
    ),
)
app.add_exception_handler(
    RefreshTokenRequired,
    create_exception_handler(
        status.HTTP_401_UNAUTHORIZED,
        "Refresh token required",
        "This endpoint requires a refresh token.",
        "REFRESH_TOKEN_REQUIRED",
        "Use a refresh token for this endpoint.",
        {"WWW-Authenticate": "Bearer"},
    ),
)
app.add_exception_handler(
    UserAlreadyExists,
    create_exception_handler(
        status.HTTP_409_CONFLICT,
        "User already exists",
        "An account with the provided email already exists.",
        "USER_ALREADY_EXISTS",
        "Use a different email address or sign in.",
    ),
)
app.add_exception_handler(
    InvalidCredentials,
    create_exception_handler(
        status.HTTP_401_UNAUTHORIZED,
        "Invalid credentials",
        "The supplied email or password is incorrect.",
        "INVALID_CREDENTIALS",
        "Check your email and password, then try again.",
    ),
)
app.add_exception_handler(
    UserNotFound,
    create_exception_handler(
        status.HTTP_404_NOT_FOUND,
        "User not found",
        "No user was found for the supplied account details.",
        "USER_NOT_FOUND",
        "Verify the account details or create an account.",
    ),
)
app.add_exception_handler(
    InsufficientPermission,
    create_exception_handler(
        status.HTTP_403_FORBIDDEN,
        "Insufficient permission",
        "You do not have permission to perform this action.",
        "INSUFFICIENT_PERMISSION",
        "Use an account with the required permissions.",
    ),
)
app.add_exception_handler(
    BookNotFound,
    create_exception_handler(
        status.HTTP_404_NOT_FOUND,
        "Book not found",
        "No book was found for the supplied ID.",
        "BOOK_NOT_FOUND",
        "Verify the book ID and try again.",
    ),
)

app.include_router(book_router, prefix=f"/api/{version}/books", tags=['Books'])
app.include_router(auth_router, prefix=f"/api/{version}/users", tags=['Users'])
app.include_router(review_router, prefix=f"/api/{version}/reviews", tags=['Reviews'])

@app.get("/", tags=['Home'])
async def home():
    return {'message': "Welcome, Its our home page......."}

