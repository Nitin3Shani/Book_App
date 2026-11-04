from fastapi import APIRouter, Depends, status
from fastapi.exceptions import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from src.auth.models import User
from .schemas import UserCreateModel, UserModel
from .service import UserService
from src.db.main import get_session
from typing import Annotated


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

