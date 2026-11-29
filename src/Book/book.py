from fastapi import APIRouter, status, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from src.Book.schemas import BookModel, BookUpdate, BookCreate
from src.db.main import get_session
from src.auth.dependencies import AccessTokenBearer, access_token_bearer, refresh_token_bearer, RoleChecker, get_current_user
from src.Book.service import BookService
from src.db.models import User
from typing import List, Annotated

book_router = APIRouter()
book_service = BookService()
roleChecker = RoleChecker(['admin', "user"])

@book_router.get("/", response_model= List[BookModel], dependencies=[Depends(roleChecker)])
async def get_all_book(db: Annotated[AsyncSession, Depends(get_session)]):
    books = await book_service.get_all_books(db)
    return books

@book_router.get("/my-books", dependencies=[Depends(roleChecker)])
async def get_my_books(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
):
    return await book_service.get_user_books(current_user.uid, db)


@book_router.post("/", response_model=BookModel, status_code= status.HTTP_201_CREATED, dependencies=[Depends(roleChecker)])
async def add_book(book_data : BookCreate, db: Annotated[AsyncSession, Depends(get_session)], current_user: Annotated[User, Depends(get_current_user)]):

    new_book = await book_service.create_book(book_data, db, owner_uid = current_user.uid)
    return new_book


@book_router.get("/{book_uid}", response_model=BookModel, status_code=status.HTTP_200_OK, dependencies=[Depends(roleChecker)])
async def get_book(book_uid: str, db: Annotated[AsyncSession, Depends(get_session)],  token_details: Annotated[dict, Depends(access_token_bearer)]):

    book = await book_service.get_book(book_uid, db)
    if book:
        return book
    else:
        raise HTTPException(status_code= status.HTTP_404_NOT_FOUND, detail="Book Not Found!")


@book_router.patch("/{book_uid}", response_model=BookModel, status_code=status.HTTP_200_OK, dependencies=[Depends(roleChecker)])
async def partial_update_book(book_uid: str, book_update: BookUpdate, db: Annotated[AsyncSession, Depends(get_session)],  token_details: Annotated[dict, Depends(access_token_bearer)]):
    updated_book = await book_service.update_book(book_uid, book_update, db)

    if updated_book is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Book not found",
        )

    return updated_book


@book_router.delete('/{book_uid}', status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(roleChecker)])
async def remove_book(book_uid: str, db: Annotated[AsyncSession, Depends(get_session)],  token_details: Annotated[dict, Depends(access_token_bearer)]):
    deleted = await book_service.delete_book(book_uid, db)

    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=" Book Not Found!")