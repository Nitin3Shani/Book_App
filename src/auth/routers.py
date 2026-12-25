import hashlib
import hmac
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from src.db.models import User
from .schemas import (
    UserCreateModel,
    UserModel,
    UserLoginModel,
    UserBooksModel,
    PasswordResetRequestModel,
    PasswordResetConfirm,
)
from .service import UserService
from .utils import (
    create_token,
    create_url_safe_token,
    decode_url_safe_token,
    decode_token,
    verify_password,
    hash_password,
    DUMMY_PASSWORD_HASH,
    MAX_SESSION_DURATION,
)
from src.celery_tasks import send_mail
from src.mail import render_email
from .dependencies import refresh_token_bearer, access_token_bearer, get_current_user, role_checker
from src.db.main import get_session
from src.db.redis_client import (
    consume_rate_limit_buckets,
    consume_jti_once,
    revoke_session,
)
from src.config import settings
from typing import Annotated
from src.errors import InvalidCredentials, InvalidToken, UserAlreadyExists

auth_router = APIRouter()
user_service = UserService()


def frontend_link(path: str) -> str:
    return f"{settings.FRONTEND_URL.rstrip('/')}/{path.lstrip('/')}"


async def enforce_auth_rate_limit(
    request: Request,
    email: str,
    *,
    key_prefix: str,
    email_limit: int,
    ip_limit: int,
    window_seconds: int,
    detail: str,
) -> None:
    client_ip = request.client.host if request.client is not None else "unknown"
    secret = settings.JWT_SECRET.encode()
    email_hash = hmac.new(
        secret, email.strip().casefold().encode(), hashlib.sha256
    ).hexdigest()
    ip_hash = hmac.new(secret, client_ip.encode(), hashlib.sha256).hexdigest()
    retry_after = await consume_rate_limit_buckets(
        [
            (f"auth-rate-limit:{key_prefix}:email:{email_hash}", email_limit),
            (f"auth-rate-limit:{key_prefix}:ip:{ip_hash}", ip_limit),
        ],
        window_seconds,
    )
    if retry_after:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=detail,
            headers={"Retry-After": str(retry_after)},
        )


@auth_router.post("/signup", status_code=status.HTTP_201_CREATED)
async def create_user_account(
    user_data: UserCreateModel,
    db: Annotated[AsyncSession, Depends(get_session)],
):
    email = user_data.email

    user_exists = await user_service.user_exists(email= email, session= db)

    if user_exists:
        raise UserAlreadyExists()

    new_user = await user_service.create_user(user_data, db)

    token = create_url_safe_token(
        {"email": str(new_user.email), "purpose": "email_verification"}
    )
    verification_link = frontend_link(f"/verify/{token}")
    verification_email = render_email(
        preheader="One quick step to finish setting up your Bookly account.",
        heading="Verify your email address",
        greeting_name=new_user.first_name,
        body_text=(
            "Thanks for joining Bookly. Confirm your email address to finish "
            "setting up your account."
        ),
        action_label="Verify email address",
        action_url=str(verification_link),
        footer_note=(
            "This link expires in 60 minutes. If you did not create a Bookly "
            "account, you can safely ignore this email."
        ),
    )
    send_mail.delay(
        [str(new_user.email)],
        "Verify your email address",
        verification_email,
    )

    return {
        "message": "Account created successfully. A verification email has been queued.",
        "user": UserModel.model_validate(new_user).model_dump(mode="json"),
    }


@auth_router.get("/verify/{token}", name="verify_user", status_code=status.HTTP_201_CREATED)
async def verify_user(
    token: str,
    db: Annotated[AsyncSession, Depends(get_session)],
):
    token_data = decode_url_safe_token(token)
    if token_data is None or not isinstance(token_data.get("email"), str):
        raise InvalidToken()
    if token_data.get("purpose") not in (None, "email_verification"):
        raise InvalidToken()

    user = await user_service.get_user_by_email(email=token_data["email"], session=db)
    if user is None:
        raise InvalidToken()

    if user.is_verified:
        return {"message": "Email address is already verified."}

    user.is_verified = True
    await db.commit()
    return {"message": "Email address verified successfully."}


@auth_router.post('/login')
async def login_user(
    login_data: UserLoginModel,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_session)],
):
    email = login_data.email
    password = login_data.password

    await enforce_auth_rate_limit(
        request,
        str(email),
        key_prefix="login",
        email_limit=5,
        ip_limit=30,
        window_seconds=15 * 60,
        detail="Too many login attempts. Please try again later.",
    )

    user = await user_service.get_user_by_email(email = email, session= db)

    if user is None:
        verify_password(password, DUMMY_PASSWORD_HASH)
        raise InvalidCredentials()

    password_valid = verify_password(password, user.password_hash)

    if not password_valid:
        raise InvalidCredentials()

    session_id = str(uuid.uuid4())
    session_expires_at = datetime.now(timezone.utc) + MAX_SESSION_DURATION
    access_token = create_token(
        user_id= str(user.uid),
        role=user.role,
        session_id=session_id,
        token_version=user.token_version,
        session_expires_at=session_expires_at,
    )

    refresh_token = create_token(
        user_id= str(user.uid),
        role=user.role,
        refresh=True,
        session_id=session_id,
        token_version=user.token_version,
        session_expires_at=session_expires_at,
    )

    return JSONResponse(
        content = {
            "message": "Login Successfull",
            "access_token": access_token,
            "refresh_token": refresh_token,
            "user": {
                "email": user.email,
                "uid": str(user.uid)
            }
        }
    )


@auth_router.get('/refresh_token')
async def get_new_access_token(
    token_details: Annotated[dict, Depends(refresh_token_bearer)],
    db: Annotated[AsyncSession, Depends(get_session)],
):
    user_id = token_details["sub"]
    user = await user_service.get_user_by_uid(uuid.UUID(user_id), db)
    if user is None or token_details["ver"] != user.token_version:
        raise InvalidToken()

    now = datetime.now(timezone.utc)
    session_expires_at = datetime.fromtimestamp(
        token_details["session_exp"], tz=timezone.utc
    )
    if session_expires_at <= now:
        raise InvalidToken()

    refresh_token_consumed = await consume_jti_once(
        token_details["jti"],
        expires_in=max(1, int(token_details["exp"] - now.timestamp())),
    )
    if not refresh_token_consumed:
        raise InvalidToken()
    new_access_token = create_token(
        user_id=user_id,
        role=user.role,
        session_id=token_details["sid"],
        token_version=user.token_version,
        session_expires_at=session_expires_at,
    )
    new_refresh_token = create_token(
        user_id=user_id,
        role=user.role,
        refresh=True,
        session_id=token_details["sid"],
        token_version=user.token_version,
        session_expires_at=session_expires_at,
    )

    return JSONResponse(
        content={
            "access_token": new_access_token,
            "refresh_token": new_refresh_token,
        }
    )


@auth_router.get("/me", response_model=UserBooksModel)
async def get_current_user(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
    _: Annotated[bool, Depends(role_checker)],
):
    return await user_service.get_user_with_details(user.uid, db)


@auth_router.post("/logout")
async def logout(token_data: dict = Depends(access_token_bearer)):
    await revoke_session(token_data["sid"])
    return JSONResponse(
        content={"message": "Logged out successfully"},
        status_code=status.HTTP_200_OK,
    )

@auth_router.post("/password-reset-request")
async def password_reset(
    email_data: PasswordResetRequestModel,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_session)],
):
    email = email_data.email

    await enforce_auth_rate_limit(
        request,
        str(email),
        key_prefix="password-reset",
        email_limit=3,
        ip_limit=10,
        window_seconds=60 * 60,
        detail="Too many password reset requests. Please try again later.",
    )

    user = await user_service.get_user_by_email(email=str(email), session=db)
    if user is not None:
        token = create_url_safe_token(
            {"email": str(user.email), "purpose": "password_reset"}
        )
        reset_link = frontend_link(f"/reset-password/{token}")
        reset_email = render_email(
            preheader="Use the secure link to reset your Bookly password.",
            heading="Reset your password",
            greeting_name=user.first_name,
            body_text=(
                "We received a request to reset the password for your Bookly "
                "account. Use the button below to choose a new password."
            ),
            action_label="Reset password",
            action_url=str(reset_link),
            footer_note=(
                "This link expires in 60 minutes. If you did not request a "
                "password reset, you can safely ignore this email; your "
                "password will not change."
            ),
        )
        send_mail.delay(
            [str(user.email)],
            "Password reset",
            reset_email,
        )
    
    return JSONResponse(
        content={
            "message": "If an account exists for that email, password reset instructions will be sent."
        },
        status_code=status.HTTP_200_OK,
    )


@auth_router.post(
    "/password-reset-confirm/{token}",
    name="reset_password",
    status_code=status.HTTP_200_OK,
)
async def reset_password(
    token: str,
    password_data: PasswordResetConfirm,
    db: Annotated[AsyncSession, Depends(get_session)],
):
    token_data = decode_url_safe_token(token)
    if (
        token_data is None
        or not isinstance(token_data.get("email"), str)
        or token_data.get("purpose") != "password_reset"
    ):
        raise InvalidToken()

    user = await user_service.get_user_by_email(email=token_data["email"], session=db)
    if user is None:
        raise InvalidToken()

    user.password_hash = hash_password(password_data.new_password)
    user.token_version += 1
    await db.commit()
    return {"message": "Password reset successfully."}
