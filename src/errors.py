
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