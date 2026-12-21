from pydantic import BaseModel, ConfigDict, Field, model_validator
from datetime import date, datetime
import uuid
from decimal import Decimal

class BookModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    uid: uuid.UUID
    user_uid: uuid.UUID | None = None
    title: str
    author: str
    publisher: str
    publish_date: date
    price: Decimal
    language: str
    created_at: datetime
    updated_at: datetime

class BookCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    author: str = Field(min_length=1, max_length=100)
    publisher: str = Field(min_length=1, max_length=100)
    publish_date: date
    price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    language: str = Field(min_length=1, max_length=50)
    
class BookUpdate(BaseModel):
    user_uid: uuid.UUID | None = None
    title: str | None = Field(default=None, min_length=1, max_length=200)
    author: str | None = Field(default=None, min_length=1, max_length=100)
    publisher: str | None = Field(default=None, min_length=1, max_length=100)
    price: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    language: str | None = Field(default=None, min_length=1, max_length=50)

    @model_validator(mode="after")
    def owner_cannot_be_cleared(self):
        if "user_uid" in self.model_fields_set and self.user_uid is None:
            raise ValueError("user_uid cannot be null.")
        return self