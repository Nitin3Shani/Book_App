from sqlalchemy.ext.asyncio import  create_async_engine
from src.config import settings
from src.Book.models import Book, Base

engine = create_async_engine(
    url= settings.DATABASE_URL,
    echo= True
)

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


        