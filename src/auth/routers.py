from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from src.db.models import User
from .schemas import UserCreateModel, UserModel, UserLoginModel, UserBooksModel
from .service import UserService
from .utils import create_token, decode_token, verify_password
from .dependencies import refresh_token_bearer, access_token_bearer, get_current_user, role_checker
from src.db.main import get_session
from src.db.redis_client import add_jti_to_blocklist
from typing import Annotated
import datetime


auth_router = APIRouter()
user_service = UserService()

@auth_router.post("/signup", response_model= UserModel, status_code= status.HTTP_201_CREATED)
async def create_user_account(user_data: UserCreateModel, db: Annotated[AsyncSession, Depends(get_session)]):
    email = user_data.email

    user_exists = await user_service.user_exists(email= email, session= db)

    if user_exists:
        raise HTTPException(status_code= status.HTTP_409_CONFLICT, detail = "User with email already exists!")

    new_user = await user_service.create_user(user_data, db)

    return new_user


@auth_router.post('/login')
async def login_user(login_data: UserLoginModel, db: Annotated[AsyncSession, Depends(get_session)]):
    email = login_data.email
    password = login_data.password

    user = await user_service.get_user_by_email(email = email, session= db)

    if user is not None:
        password_valid = verify_password(password, user.password_hash)

        if password_valid:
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

    raise HTTPException(
        status_code= status.HTTP_401_UNAUTHORIZED,
        detail= "Invalid Email or Password"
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