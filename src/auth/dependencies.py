from fastapi import HTTPException, Request, status
from fastapi.security import HTTPBearer
from fastapi.security.http import HTTPAuthorizationCredentials

from .utils import decode_token


class TokenBearer(HTTPBearer):
    expected_type: str  # set in subclasses

    def __init__(self, auto_error: bool = True):
        super().__init__(auto_error=auto_error)

    async def __call__(self, request: Request) -> dict:
        creds: HTTPAuthorizationCredentials | None = await super().__call__(request)

        token_data = decode_token(creds.credentials)

        if token_data is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired token",
                headers={"WWW-Authenticate": "Bearer"},
            )

        if token_data.get("type") != self.expected_type:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Provide a {self.expected_type} token",
                headers={"WWW-Authenticate": "Bearer"},
            )

        return token_data


class AccessTokenBearer(TokenBearer):
    expected_type = "access"


class RefreshTokenBearer(TokenBearer):
    expected_type = "refresh"


access_token_bearer = AccessTokenBearer()
refresh_token_bearer = RefreshTokenBearer()


