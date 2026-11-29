from uuid import UUID

from fastapi import HTTPException, Request, status, Depends
from fastapi.security import HTTPBearer
from fastapi.security.http import HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from src.db.redis_client import token_in_blocklist
from src.db.main import get_session
from .service import UserService
from .utils import decode_token
from typing import Annotated, List
from src.db.models import User

userservice = UserService()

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

        if await token_in_blocklist(token_data["jti"]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has been revoked",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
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
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token subject",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = await userservice.get_user_by_uid(user_id, db)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


class RoleChecker:
    def __init__(self, allowed_roles: List[str]) -> None:
        self.allowed_roles = allowed_roles

    def __call__(self, current_user: User = Depends(get_current_user)):

        if current_user.role in self.allowed_roles:
            return True

        raise HTTPException(
            status_code= status.HTTP_403_FORBIDDEN,
            detail= "You are allow to perform this action"
        )

        
role_checker = RoleChecker(['admin', 'user'])
