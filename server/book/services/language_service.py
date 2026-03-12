from server.book.models.book import Language
from sqlalchemy.ext.asyncio import AsyncSession
from server.book.schemas.language_schema import LanguageCreate, LanguageUpdate
from typing import Optional, Sequence
from sqlalchemy.future import select


class LanguageService:
    @staticmethod
    async def get(db: AsyncSession, language_id: int) -> Optional[Language]:
        result = await db.execute(select(Language).where(Language.id == language_id))
        return result.scalars().first()

    @staticmethod
    async def get_multi(db: AsyncSession, code: Optional[str] = None) -> Sequence[Language]:
        query = select(Language)
        if code:
            query = query.where(Language.code == code.lower())
        result = await db.execute(query)
        return result.scalars().all()

    @staticmethod
    async def create(db: AsyncSession, obj_in: LanguageCreate) -> Language:
        db_obj = Language(**obj_in.model_dump())
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    @staticmethod
    async def update(db: AsyncSession, db_obj: Language, obj_in: LanguageUpdate) -> Language:
        for field, value in obj_in.model_dump(exclude_unset=True).items():
            setattr(db_obj, field, value)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    @staticmethod
    async def remove(db: AsyncSession, language_id: int) -> Optional[Language]:
        result = await db.execute(select(Language).where(Language.id == language_id))
        obj = result.scalars().first()
        if obj:
            await db.delete(obj)
            await db.commit()
        return obj 