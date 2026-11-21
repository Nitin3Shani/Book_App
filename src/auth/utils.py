import uuid
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from src.config import settings

password_hash = PasswordHash.recommended()

ACCESS_TOKEN_EXPIRE = timedelta(minutes=30)
REFRESH_TOKEN_EXPIRE = timedelta(days=7)


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return password_hash.verify(plain_password, hashed_password)


def create_token(user_id: int | str, role: str = "user", refresh: bool = False,
                 expiry: timedelta | None = None) -> str:
    now = datetime.now(timezone.utc)
    default = REFRESH_TOKEN_EXPIRE if refresh else ACCESS_TOKEN_EXPIRE
    payload = {
        "sub": str(user_id),
        "role": role,
        "iat": now,
        "exp": now + (expiry or default),
        "jti": str(uuid.uuid4()),
        "type": "refresh" if refresh else "access",
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(
            token,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": ["exp", "sub", "jti"]},
        )
    except jwt.PyJWTError:
        return None