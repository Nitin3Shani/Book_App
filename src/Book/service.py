from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status
from src.db.models import Book, User
from src.Book.schemas import BookCreate, BookUpdate, BookModel
from src.errors import InsufficientPermission
import uuid


class BookService:
    async def get_all_books(self, session: AsyncSession):
        statement = select(Book).order_by(Book.created_at.desc())
        result = await session.execute(statement)
        return result.scalars().all()

    async def get_book(self, book_uid: str, session: AsyncSession):
        statement = select(Book).where(Book.uid == book_uid)
        result = await session.execute(statement)
        return result.scalars().first()

    async def get_user_books(self, user_id: uuid.UUID, session: AsyncSession):
        statement = select(Book).where(Book.user_uid == user_id)
        result = await session.execute(statement)
        return result.scalars().all()

    async def create_book(self, book_data: BookCreate, session: AsyncSession, owner_uid: uuid.UUID):
        book_data_dict = book_data.model_dump()
        new_book = Book(**book_data_dict, user_uid=owner_uid)
        session.add(new_book)
        await session.commit()
        await session.refresh(new_book)

        return new_book

    async def update_book(
        self,
        book_uid: str,
        update_data: BookUpdate,
        session: AsyncSession,
        *,
        actor_uid: uuid.UUID,
        is_admin: bool = False,
    ):
        book = await self.get_book(book_uid, session)

        if book is None:
            return None

        if book.user_uid != actor_uid and not is_admin:
            raise InsufficientPermission()

        update_dict = update_data.model_dump(exclude_unset=True)
        if "user_uid" in update_dict:
            owner_uid = update_dict["user_uid"]
            if owner_uid is None:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Book owner cannot be cleared.",
                )
            owner = await session.get(User, owner_uid)
            if owner is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Book owner not found",
                )

        for key, value in update_dict.items():
            setattr(book, key, value)

        await session.commit()
        await session.refresh(book)

        return book

    async def delete_book(
        self,
        book_uid: str,
        session: AsyncSession,
        *,
        actor_uid: uuid.UUID,
        is_admin: bool = False,
    ):
        book = await self.get_book(book_uid, session)

        if book is None:
            return False

        if book.user_uid != actor_uid and not is_admin:
            raise InsufficientPermission()

        await session.delete(book)
        await session.commit()

        return True