from fastapi import APIRouter, status, HTTPException

from src.Book.book_database import books
from src.Book.schemas import BookModel
from src.Book.schemas import BookUpdate

from typing import List

book_router = APIRouter()

@book_router.get("/", response_model= List[BookModel])
async def get_all_book():
    return books

@book_router.post("/", response_model=BookModel, status_code= status.HTTP_201_CREATED)
async def add_book(book_data = BookModel) -> dict:

    new_book = book_data.model_dump()

    books.append(new_book)

    return new_book


@book_router.get("/{book_id}", response_model=BookModel, status_code=status.HTTP_200_OK)
async def get_book(book_id: int) -> dict:

    for book in books:
        if book_id == book['Id']:
            return book

    raise HTTPException(status_code= status.HTTP_404_NOT_FOUND, detail="Book Not Found!")


@book_router.patch("/{book_id}", response_model=BookUpdate, status_code=status.HTTP_200_OK)
async def partial_update_book(book_id: int, book_update: BookUpdate) -> dict:

    for book in books:
        if book_id == book['Id']:
            updated_book = book_update.model_dump(exclude_unset= True)
            if not updated_book:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No fields provided to update",
                )
            book.update(updated_book)
            return book

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Book Not Found!",
    )

@book_router.delete('/{book_id}', status_code = status.HTTP_204_NO_CONTENT)
async def remove_book(book_id: int):

    for book in books:
        if book_id == book['Id']:
            books.remove(book)
            return

    raise HTTPException(status_code= status.HTTP_404_NOT_FOUND, detail=" Book Not Found!")