from uuid import UUID

from src.db.models import User
from .schemas import UserCreateModel
from .utils import hash_password, verify_password
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload


class UserService:
    async def get_user_by_email(self, email: str, session: AsyncSession):
        statement = select(User).where(User.email == email)
        user = await session.execute(statement)
        return user.scalars().first()

    async def get_user_by_uid(self, uid: UUID, session: AsyncSession):
        statement = select(User).where(User.uid == uid)
        user = await session.execute(statement)
        return user.scalars().first()

    async def get_user_with_details(self, uid: UUID, session: AsyncSession):
        statement = (
            select(User)
            .options(selectinload(User.books), selectinload(User.reviews))
            .where(User.uid == uid)
        )
        user = await session.execute(statement)
        return user.scalars().first()


    async def user_exists(self, email: str, session: AsyncSession):
        user = await self.get_user_by_email(email, session)
        return True if user is not None else False


    async def create_user(self, user_data: UserCreateModel, session: AsyncSession):
        user_data_dict = user_data.model_dump(exclude={"password"})

        new_user = User(
            **user_data_dict,
            password_hash=hash_password(user_data.password),
            role = "user"
        )

        session.add(new_user)
        await session.commit()
        await session.refresh(new_user)

        return new_user
        
