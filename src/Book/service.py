from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from src.db.models import Book
from src.Book.schemas import BookCreate, BookUpdate, BookModel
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

    async def update_book(self, book_uid: str, update_data: BookUpdate, session: AsyncSession):
        book = await self.get_book(book_uid, session)

        if book is None:
            return None

        update_dict = update_data.model_dump(exclude_unset=True)
        for key, value in update_dict.items():
            setattr(book, key, value)

        await session.commit()
        await session.refresh(book)

        return book

    async def delete_book(self, book_uid: str, session: AsyncSession):
        book = await self.get_book(book_uid, session)

        if book is None:
            return False

        await session.delete(book)
        await session.commit()

        return True