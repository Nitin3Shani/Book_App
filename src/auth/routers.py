from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import JSONResponse
from fastapi_mail import MessageType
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
from .dependencies import refresh_token_bearer, access_token_bearer, get_current_user, role_checker
from src.db.main import get_session
from src.db.redis_client import add_jti_to_blocklist
from typing import Annotated
from src.errors import InvalidCredentials, InvalidToken, UserAlreadyExists, UserNotFound
from src.mail import mail, create_message


auth_router = APIRouter()
user_service = UserService()

@auth_router.post("/send_mail")
async def sending_mail(emails: EmailModel):
    mails = emails.addresses

    html = "<h1> Welcome to the app </h1>"
    message = create_message(
        recipients= mails,
        subject="Welcome",
        body=html
    )

    await mail.send_message(message)
    return {"message": "email sent successfully"}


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
    message = create_message(
        recipients=[str(new_user.email)],
        subject="Verify your email address",
        body=(
            "<p>Thanks for creating an account.</p>"
            f'<p><a href="{verification_link}">Verify your email address</a></p>'
        ),
        subtype=MessageType.html,
    )
    await mail.send_message(message)

    return {
        "message": "Account created successfully. Check your email to verify your account.",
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
        message = create_message(
            recipients=[str(user.email)],
            subject="Password reset",
            body=(
                "<p>Click the link below to reset your password.</p>"
                f'<p><a href="{reset_link}">Reset your password</a></p>'
            ),
            subtype=MessageType.html,
        )
        await mail.send_message(message)
    
    return JSONResponse(
        content={
            "message": "If an account exists for that email, password reset instructions have been sent."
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
