import logging

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from server.config import settings


class DbTools:
    @staticmethod
    async def check_db_connection() -> None:
        engine = None
        try:
            engine = create_async_engine(settings.DATABASE_URL, echo=True)
            async_session = sessionmaker(  # type: ignore
                bind=engine, class_=AsyncSession, expire_on_commit=False
            )
            async with async_session() as session:
                result = await session.execute(text("SELECT 1"))
                value = result.scalar()
                logging.info(
                    f"Connection to database using SQLAlchemy successful."
                    f"Result: {value}"
                )
        except Exception as error:
            logging.error(f"Error while connecting to the database: {error}")
            raise error
        finally:
            if engine is not None:
                # Dispose of the engine
                await engine.dispose()
                print("Database connection closed.")
