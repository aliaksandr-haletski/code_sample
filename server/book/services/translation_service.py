from server.book.models.book import Translation
from sqlalchemy.ext.asyncio import AsyncSession
from server.book.schemas.translation_schema import TranslationCreate, TranslationUpdate
from typing import Optional, Sequence
from sqlalchemy.future import select


class TranslationService:
    @staticmethod
    async def get(db: AsyncSession, translation_id: int) -> Optional[Translation]:
        result = await db.execute(select(Translation).where(Translation.id == translation_id))
        return result.scalars().first()

    @staticmethod
    async def get_multi(db: AsyncSession, language_id: Optional[int] = None, ids: Optional[list] = None) -> Sequence[Translation]:
        query = select(Translation)
        if language_id is not None:
            query = query.where(Translation.language_id == language_id)
        if ids is not None:
            query = query.where(Translation.id.in_(ids))
        result = await db.execute(query)
        return result.scalars().all()

    @staticmethod
    async def create(db: AsyncSession, obj_in: TranslationCreate) -> Translation:
        db_obj = Translation(**obj_in.model_dump())
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    @staticmethod
    async def update(db: AsyncSession, db_obj: Translation, obj_in: TranslationUpdate) -> Translation:
        for field, value in obj_in.model_dump(exclude_unset=True).items():
            setattr(db_obj, field, value)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    @staticmethod
    async def remove(db: AsyncSession, translation_id: int) -> Optional[Translation]:
        result = await db.execute(select(Translation).where(Translation.id == translation_id))
        obj = result.scalars().first()
        if obj:
            await db.delete(obj)
            await db.commit()
        return obj 