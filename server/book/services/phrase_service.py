from server.book.models.book import Phrase
from sqlalchemy.ext.asyncio import AsyncSession
from server.book.schemas.phrase_schema import PhraseCreate, PhraseUpdate
from typing import Optional, Sequence
from sqlalchemy.future import select


class PhraseService:
    @staticmethod
    async def get(db: AsyncSession, phrase_id: int) -> Optional[Phrase]:
        result = await db.execute(select(Phrase).where(Phrase.id == phrase_id))
        return result.scalars().first()

    @staticmethod
    async def get_multi(db: AsyncSession) -> Sequence[Phrase]:
        result = await db.execute(select(Phrase))
        return result.scalars().all()

    @staticmethod
    async def create(db: AsyncSession, obj_in: PhraseCreate) -> Phrase:
        db_obj = Phrase(**obj_in.model_dump())
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    @staticmethod
    async def update(db: AsyncSession, db_obj: Phrase, obj_in: PhraseUpdate) -> Phrase:
        for field, value in obj_in.model_dump(exclude_unset=True).items():
            setattr(db_obj, field, value)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    @staticmethod
    async def remove(db: AsyncSession, phrase_id: int) -> Optional[Phrase]:
        result = await db.execute(select(Phrase).where(Phrase.id == phrase_id))
        obj = result.scalars().first()
        if obj:
            await db.delete(obj)
            await db.commit()
        return obj 