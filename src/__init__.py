from fastapi import FastAPI
from src.Book.book import book_router

version = 'v1'

app = FastAPI(
    title= 'Bookly',
    description= 'A REST API for a book review web service',
    version= version
)

app.include_router(book_router, prefix=f"/api/{version}/books", tags=['Books'])

@app.get("/", tags=['Home'])
async def home():
    return {'message': "Welcome, Its our home page......."}

