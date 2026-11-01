from sqlalchemy.ext.asyncio import  create_async_engine, AsyncSession, async_sessionmaker
from src.config import settings
from src.Book.models import  Base

from collections.abc import AsyncGenerator


engine = create_async_engine(
    url= settings.DATABASE_URL,
    echo= True
)

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


AsyncLocalSession = async_sessionmaker(bind= engine, class_= AsyncSession, expire_on_commit= False)

async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncLocalSession() as session:
        yield session