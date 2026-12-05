from fastapi import FastAPI, status
from typing import Callable
from fastapi.requests import Request
from fastapi.responses import JSONResponse


class BooklyException(Exception):
    """This is the base class of all bookly errors."""
    pass

class InvalidToken(BooklyException):
    """User has provided an invalid or expired token."""
    pass

class AccessTokenRequired(BooklyException):
    """User has provided a refresh token when an access token is needed."""
    pass

class RefreshTokenRequired(BooklyException):
    """User has provided a access token when an refresh token is needed."""
    pass

class UserAlreadyExists(BooklyException):
    """User has provided an email for a user who exists during sign up."""
    pass

class InvalidCredentials(BooklyException):
    """User has provided wrong email or password during login."""
    pass

class UserNotFound(BooklyException):
    """User has provided an email for a user who does not exist during sign in."""
    pass

class InsufficientPermission(BooklyException):
    """User does not have the necsessary permissions to perform an action."""
    pass

class BookNotFound(BooklyException):
    """Book not found."""
    pass

class AccountNotVerified(BooklyException):
    """Account not yet verified"""
    pass

def create_exception_handler(
    status_code: int,
    title: str,
    detail: str,
    error_code: str,
    resolution: str,
    headers: dict[str, str] | None = None,
) -> Callable[[Request, Exception], JSONResponse]:
    async def exception_handler(request: Request, exc: Exception):
        return JSONResponse(
            status_code=status_code,
            media_type="application/problem+json",
            headers=headers,
            content={
                "type": f"urn:bookly:problem:{error_code.lower().replace('_', '-')}",
                "title": title,
                "status": status_code,
                "detail": detail,
                "instance": request.url.path,
                "error_code": error_code,
                "resolution": resolution,
            },
        )

    return exception_handler


def register_all_errors(app: FastAPI):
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
        AccountNotVerified,
        create_exception_handler(
            status.HTTP_403_FORBIDDEN,
            "Account not verified",
            "Your account email address has not been verified.",
            "ACCOUNT_NOT_VERIFIED",
            "Verify your email address using the link sent to your inbox, then try again.",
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