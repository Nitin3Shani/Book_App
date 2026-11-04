from fastapi import FastAPI
from src.Book.book import book_router
from src.auth.routers import auth_router
from src.db.main import init_db, engine
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    print(f'Serving is starting....')
    await init_db()
    yield
    print(f"Server has been stopped....")
    await engine.dispose()

version = 'v1'

app = FastAPI(
    title= 'Bookly',
    description= 'A REST API for a book review web service',
    version= version,
    lifespan= lifespan
)

app.include_router(book_router, prefix=f"/api/{version}/books", tags=['Books'])
app.include_router(auth_router, prefix=f"/api/{version}/users", tags=['Users'])

@app.get("/", tags=['Home'])
async def home():
    return {'message': "Welcome, Its our home page......."}

