from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.Book.service import BookService
from src.auth.service import UserService
from src.db.models import Review
from src.reviews.schema import ReviewCreate, ReviewUpdate

user_service = UserService()
book_service = BookService()

class ReviewService:
    async def get_all_reviews(self, session: AsyncSession):
        statement = select(Review).order_by(Review.created_at.desc())
        result = await session.execute(statement)
        return result.scalars().all()

    async def get_review(self, review_uid: UUID, session: AsyncSession):
        statement = select(Review).where(Review.uid == review_uid)
        result = await session.execute(statement)
        return result.scalars().first()

    async def get_book_reviews(self, book_uid: UUID, session: AsyncSession):
        statement = (
            select(Review)
            .where(Review.book_id == book_uid)
            .order_by(Review.created_at.desc())
        )
        result = await session.execute(statement)
        return result.scalars().all()

    async def get_reviews(self, book_uid: UUID, session: AsyncSession):
        return await self.get_book_reviews(book_uid, session)

    async def add_review_to_book(
        self,
        user_email: str,
        book_uid: UUID,
        review_data: ReviewCreate,
        session: AsyncSession,
    ):
        book = await book_service.get_book(book_uid, session)
        if book is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Book not found",
            )

        user = await user_service.get_user_by_email(user_email, session)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found",
            )

        new_review = Review(
            **review_data.model_dump(),
            book_id=book.uid,
            user_id=user.uid,
        )
        session.add(new_review)
        await session.commit()
        await session.refresh(new_review)
        return new_review

    async def create_review(
        self,
        review_data: ReviewCreate,
        session: AsyncSession,
        user_uid: UUID,
        book_uid: UUID,
    ):
        new_review = Review(
            **review_data.model_dump(),
            book_id=book_uid,
            user_id=user_uid,
        )
        session.add(new_review)
        await session.commit()
        await session.refresh(new_review)
        return new_review

    async def update_review(
        self,
        review_uid: UUID,
        update_data: ReviewUpdate,
        session: AsyncSession,
    ):
        review = await self.get_review(review_uid, session)
        if review is None:
            return None

        update_dict = update_data.model_dump(exclude_unset=True)
        for key, value in update_dict.items():
            setattr(review, key, value)

        await session.commit()
        await session.refresh(review)
        return review

    async def delete_review(self, review_uid: UUID, session: AsyncSession):
        review = await self.get_review(review_uid, session)
        if review is None:
            return False

        await session.delete(review)
        await session.commit()
        return True
    