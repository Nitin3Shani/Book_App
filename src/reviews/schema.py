import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ReviewCreate(BaseModel):
    review_text: str = Field(min_length=1)
    rating: int = Field(ge=1, le=5)


class ReviewCreateModel(ReviewCreate):
    pass


class ReviewUpdate(BaseModel):
    review_text: str | None = Field(default=None, min_length=1)
    rating: int | None = Field(default=None, ge=1, le=5)


class ReviewUpdateModel(ReviewUpdate):
    pass


class ReviewModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    uid: uuid.UUID
    book_id: uuid.UUID
    user_id: uuid.UUID
    review_text: str
    rating: int = Field(ge=1, le=5)
    created_at: datetime
    