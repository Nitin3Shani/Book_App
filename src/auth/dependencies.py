from uuid import UUID

from fastapi import HTTPException, Request, status, Depends
from fastapi.security import HTTPBearer
from fastapi.security.http import HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from src.db.redis_client import session_is_revoked, token_in_blocklist
from src.db.main import get_session
from .service import UserService
from .utils import decode_token
from typing import Annotated, List
from src.db.models import User
from src.errors import (
    AccessTokenRequired,
    InsufficientPermission,
    InvalidToken,
    RefreshTokenRequired,
    AccountNotVerified
)

userservice = UserService()

class TokenBearer(HTTPBearer):
    expected_type: str  # set in subclasses

    def __init__(self, auto_error: bool = False):
        super().__init__(auto_error=auto_error)

    async def __call__(self, request: Request) -> dict:
        creds: HTTPAuthorizationCredentials | None = await super().__call__(request)

        if creds is None:
            raise InvalidToken()

        token_data = decode_token(creds.credentials)

        if token_data is None:
            raise InvalidToken()

        if token_data.get("type") != self.expected_type:
            if self.expected_type == "access":
                raise AccessTokenRequired()
            raise RefreshTokenRequired()

        if await token_in_blocklist(token_data["jti"]):
            raise InvalidToken()
        if await session_is_revoked(token_data["sid"]):
            raise InvalidToken()
        
        return token_data


class AccessTokenBearer(TokenBearer):
    expected_type = "access"


class RefreshTokenBearer(TokenBearer):
    expected_type = "refresh"

access_token_bearer = AccessTokenBearer()
refresh_token_bearer = RefreshTokenBearer()

async def get_current_user(token_details: Annotated[dict, Depends(access_token_bearer)], db : Annotated[AsyncSession, Depends(get_session)]):
    try:
        user_id = UUID(token_details["sub"])
    except (KeyError, ValueError, TypeError):
        raise InvalidToken()

    user = await userservice.get_user_by_uid(user_id, db)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if token_details["ver"] != user.token_version:
        raise InvalidToken()

    return user


class RoleChecker:
    def __init__(self, allowed_roles: List[str]) -> None:
        self.allowed_roles = allowed_roles

    def __call__(self, current_user: User = Depends(get_current_user)):

        if not current_user.is_verified:
            raise AccountNotVerified()
        
        if current_user.role in self.allowed_roles:
            return True

        raise InsufficientPermission()

        
role_checker = RoleChecker(['admin', 'user'])
