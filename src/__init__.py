from fastapi import FastAPI
from src.Book.book import book_router
from src.auth.routers import auth_router
from src.reviews.routes import review_router
from src.db.main import  engine
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    print(f'Serving is starting....')
    yield
    print(f"Server has been stopped....")
    await engine.dispose()

version = 'v1'

app = FastAPI(
    title= 'Bookly',
    description= 'A REST API for a book review web service',
    version= version,
)

app.include_router(book_router, prefix=f"/api/{version}/books", tags=['Books'])
app.include_router(auth_router, prefix=f"/api/{version}/users", tags=['Users'])
app.include_router(review_router, prefix=f"/api/{version}/reviews", tags=['Reviews'])

@app.get("/", tags=['Home'])
async def home():
    return {'message': "Welcome, Its our home page......."}

