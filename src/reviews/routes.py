from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.dependencies import RoleChecker, get_current_user
from src.db.main import get_session
from src.db.models import User
from src.reviews.schema import ReviewCreate, ReviewModel, ReviewUpdate
from src.reviews.service import ReviewService

review_router = APIRouter()
review_service = ReviewService()
role_checker = RoleChecker(["admin", "user"])


@review_router.get(
    "/",
    response_model=list[ReviewModel],
    dependencies=[Depends(role_checker)],
)
async def get_all_reviews(
    db: Annotated[AsyncSession, Depends(get_session)],
):
    return await review_service.get_all_reviews(db)


@review_router.get(
    "/books/{book_uid}",
    response_model=list[ReviewModel],
    dependencies=[Depends(role_checker)],
)
async def get_book_reviews(
    book_uid: UUID,
    db: Annotated[AsyncSession, Depends(get_session)],
):
    return await review_service.get_book_reviews(book_uid, db)


@review_router.post(
    "/books/{book_uid}",
    response_model=ReviewModel,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(role_checker)],
)
async def add_review_to_book(
    book_uid: UUID,
    review_data: ReviewCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
):
    review = await review_service.add_review_to_book(
        current_user.email,
        book_uid,
        review_data,
        db,
    )
    return review


@review_router.get(
    "/{review_uid}",
    response_model=ReviewModel,
    dependencies=[Depends(role_checker)],
)
async def get_review(
    review_uid: UUID,
    db: Annotated[AsyncSession, Depends(get_session)],
):
    review = await review_service.get_review(review_uid, db)
    if review is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Review not found",
        )
    return review


@review_router.patch(
    "/{review_uid}",
    response_model=ReviewModel,
    dependencies=[Depends(role_checker)],
)
async def update_review(
    review_uid: UUID,
    update_data: ReviewUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
):
    review = await review_service.get_review(review_uid, db)
    if review is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Review not found",
        )
    if review.user_id != current_user.uid and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only update your own reviews",
        )

    return await review_service.update_review(review_uid, update_data, db)


@review_router.delete(
    "/{review_uid}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(role_checker)],
)
async def delete_review(
    review_uid: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
):
    review = await review_service.get_review(review_uid, db)
    if review is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Review not found",
        )
    if review.user_id != current_user.uid and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete your own reviews",
        )

    await review_service.delete_review(review_uid, db)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
