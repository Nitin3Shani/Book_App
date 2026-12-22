import uuid
from datetime import datetime, timedelta, timezone
from itsdangerous import BadSignature, URLSafeTimedSerializer
import jwt
from pwdlib import PasswordHash
from src.config import settings

password_hash = PasswordHash.recommended()
DUMMY_PASSWORD_HASH = password_hash.hash("bookly-dummy-user-password")

ACCESS_TOKEN_EXPIRE = timedelta(minutes=30)
REFRESH_TOKEN_EXPIRE = timedelta(days=7)
MAX_SESSION_DURATION = timedelta(days=30)


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return password_hash.verify(plain_password, hashed_password)


def create_token(user_id: int | str, role: str = "user", refresh: bool = False,
                 expiry: timedelta | None = None, *, session_id: str | None = None,
                 token_version: int = 0,
                 session_expires_at: datetime | None = None) -> str:
    now = datetime.now(timezone.utc)
    if session_expires_at is None:
        session_expires_at = now + MAX_SESSION_DURATION
    elif session_expires_at.tzinfo is None:
        session_expires_at = session_expires_at.replace(tzinfo=timezone.utc)
    if session_expires_at <= now:
        raise ValueError("The token session has expired.")

    session_expiry = min(now + (expiry or (
        REFRESH_TOKEN_EXPIRE if refresh else ACCESS_TOKEN_EXPIRE
    )), session_expires_at)

    payload = {
        "sub": str(user_id),
        "role": role,
        "iat": now,
        "exp": session_expiry,
        "jti": str(uuid.uuid4()),
        "type": "refresh" if refresh else "access",
        "sid": session_id or str(uuid.uuid4()),
        "ver": token_version,
        "session_exp": int(session_expires_at.timestamp()),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(
            token,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM],
            options={
                "require": ["exp", "sub", "jti", "sid", "ver", "session_exp"]
            },
        )
    except jwt.PyJWTError:
        return None


serializer = URLSafeTimedSerializer(
    secret_key=settings.JWT_SECRET,
    salt="email-configuration",
)


EMAIL_VERIFICATION_TOKEN_MAX_AGE_SECONDS = 60 * 60


def create_url_safe_token(data: dict) -> str:
    return serializer.dumps(data)


def decode_url_safe_token(token: str) -> dict | None:
    try:
        return serializer.loads(token, max_age=EMAIL_VERIFICATION_TOKEN_MAX_AGE_SECONDS)
    except BadSignature:
        return None


