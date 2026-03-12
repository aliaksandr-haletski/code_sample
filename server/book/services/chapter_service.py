from server.book.models.book import Chapter
from sqlalchemy.ext.asyncio import AsyncSession
from server.book.schemas.chapter_schema import ChapterCreate, ChapterUpdate
from typing import List, Optional, Sequence
from sqlalchemy.future import select

class ChapterService:
    @staticmethod
    async def get(db: AsyncSession, chapter_id: int) -> Optional[Chapter]:
        result = await db.execute(select(Chapter).where(Chapter.id == chapter_id))
        return result.scalars().first()

    @staticmethod
    async def get_multi(
        db: AsyncSession,
        book_id: Optional[int] = None,
        order: Optional[int] = None,
        name: Optional[str] = None,
        ids: Optional[List[int]] = None
    ) -> Sequence[Chapter]:
        stmt = select(Chapter)
        if book_id is not None:
            stmt = stmt.where(Chapter.book_id == book_id)
        if order is not None:
            stmt = stmt.where(Chapter.order == order)
        if name is not None:
            stmt = stmt.where(Chapter.name == name)
        if ids is not None:
            stmt = stmt.where(Chapter.id.in_(ids))
        result = await db.execute(stmt)
        return result.scalars().all()

    @staticmethod
    async def create(db: AsyncSession, obj_in: ChapterCreate) -> Chapter:
        db_obj = Chapter(**obj_in.model_dump())
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    @staticmethod
    async def update(db: AsyncSession, db_obj: Chapter, obj_in: ChapterUpdate) -> Chapter:
        for field, value in obj_in.model_dump(exclude_unset=True).items():
            setattr(db_obj, field, value)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    @staticmethod
    async def remove(db: AsyncSession, chapter_id: int) -> Optional[Chapter]:
        result = await db.execute(select(Chapter).where(Chapter.id == chapter_id))
        obj = result.scalars().first()
        if obj:
            await db.delete(obj)
            await db.commit()
        return obj 