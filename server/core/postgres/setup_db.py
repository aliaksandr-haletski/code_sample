from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy import create_engine

from server.config import settings

Base = declarative_base()

engine = create_async_engine(settings.DATABASE_URL, echo=False)

# Sync engine for Celery tasks
sync_engine = create_engine(settings.DATABASE_URL.replace("postgresql+asyncpg", "postgresql"), echo=False)
sync_session = sessionmaker(
    sync_engine,
    expire_on_commit=False,
    autoflush=True,
    autocommit=False,
)

async_session = async_sessionmaker(
    engine,
    expire_on_commit=False,
    autoflush=True,
    autocommit=False,
)


async def get_session() -> AsyncSession:
    """Getting an async session"""
    async with async_session() as session:
        yield session


async def init_models() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
