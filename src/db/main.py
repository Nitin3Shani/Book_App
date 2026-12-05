from sqlalchemy.ext.asyncio import  create_async_engine, AsyncSession, async_sessionmaker
from src.config import settings
from src.config import Base

from collections.abc import AsyncGenerator


engine = create_async_engine(
    url= settings.DATABASE_URL,
)

AsyncLocalSession = async_sessionmaker(bind= engine, class_= AsyncSession, expire_on_commit= False)

async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncLocalSession() as session:
        yield session