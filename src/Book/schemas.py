from pydantic import BaseModel
from datetime import date

class BookModel(BaseModel):
    Id: int
    Title: str
    Author: str
    Publisher: str
    Publish_date: date
    Price: float
    Language: str

class BookUpdate(BaseModel):
    Title: str | None = None
    Author: str | None = None
    Publisher: str | None = None
    Price: float | None = None
    Language: str | None = None