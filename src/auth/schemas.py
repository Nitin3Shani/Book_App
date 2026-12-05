import uuid
from datetime import datetime
from src.Book.schemas import BookModel
from src.reviews.schema import ReviewModel
from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator
from typing import List


class UserCreateModel(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr = Field(max_length=255)
    password: str = Field(min_length=8, max_length=128)
    first_name: str = Field(max_length=50)
    last_name: str = Field(max_length=50)

class UserLoginModel(BaseModel):
    email: EmailStr = Field(max_length=255)
    password: str = Field(min_length=8, max_length=128)
    
class UserModel(BaseModel):
    uid: uuid.UUID
    username: str
    email: EmailStr
    first_name: str
    last_name: str
    role: str
    is_verified: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UserBooksModel(UserModel):
    books: List[BookModel] = Field(default_factory=list)
    reviews: List[ReviewModel] = Field(default_factory=list)


class EmailModel(BaseModel):
    addresses: List[EmailStr]   


class PasswordResetRequestModel(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    new_password: str = Field(min_length=8, max_length=128)
    confirm_new_password: str = Field(min_length=8, max_length=128)

    @model_validator(mode="after")
    def passwords_match(self):
        if self.new_password != self.confirm_new_password:
            raise ValueError("Passwords do not match.")
        return self

