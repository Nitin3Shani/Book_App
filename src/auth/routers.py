from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from src.db.models import User
from .schemas import (
    UserCreateModel,
    UserModel,
    UserLoginModel,
    UserBooksModel,
    EmailModel,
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
)
from src.celery_tasks import send_mail
from src.mail import render_email
from .dependencies import refresh_token_bearer, access_token_bearer, get_current_user, role_checker
from src.db.main import get_session
from src.db.redis_client import add_jti_to_blocklist
from typing import Annotated
from src.errors import InvalidCredentials, InvalidToken, UserAlreadyExists, UserNotFound

auth_router = APIRouter()
user_service = UserService()

@auth_router.post("/send_mail", status_code=status.HTTP_202_ACCEPTED)
async def sending_mail(emails: EmailModel):
    mails = emails.addresses
    subject = "Welcome to Bookly"
    html = render_email(
        preheader="Welcome to Bookly. We're glad you're here.",
        heading="Welcome to Bookly",
        greeting_name="there",
        body_text="Thanks for being part of our community. We're glad you're here.",
        footer_note="If you were not expecting this email, you can safely ignore it.",
    )
    send_mail.delay(mails, subject, html)
    return {"message": "Email task queued successfully."}


@auth_router.post("/signup", status_code=status.HTTP_201_CREATED)
async def create_user_account(
    user_data: UserCreateModel,
    request: Request,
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
    verification_link = request.url_for("verify_user", token=token)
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
async def login_user(login_data: UserLoginModel, db: Annotated[AsyncSession, Depends(get_session)]):
    email = login_data.email
    password = login_data.password

    user = await user_service.get_user_by_email(email = email, session= db)

    if user is None:
        raise UserNotFound()

    password_valid = verify_password(password, user.password_hash)

    if not password_valid:
        raise InvalidCredentials()

    access_token = create_token(
        user_id= str(user.uid),
        role = user.role
    )

    refresh_token = create_token(
        user_id= str(user.uid),
        role = user.role,
        refresh= True,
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
async def get_new_access_token(token_details: dict = Depends(refresh_token_bearer)):
    user_id = token_details["sub"]

    new_access_token = create_token(user_id=user_id)

    return JSONResponse(content={"access_token": new_access_token})


@auth_router.get("/me", response_model=UserBooksModel)
async def get_current_user(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
    _: Annotated[bool, Depends(role_checker)],
):
    return await user_service.get_user_with_details(user.uid, db)


@auth_router.post("/logout")
async def logout(token_data: dict = Depends(access_token_bearer)):
    await add_jti_to_blocklist(token_data["jti"])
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

    user = await user_service.get_user_by_email(email=str(email), session=db)
    if user is not None:
        token = create_url_safe_token(
            {"email": str(user.email), "purpose": "password_reset"}
        )
        reset_link = request.url_for("reset_password", token=token)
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
    await db.commit()
    return {"message": "Password reset successfully."}
