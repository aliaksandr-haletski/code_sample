from server.book.models.book import Verse, VerseMapper, Chapter
from sqlalchemy.ext.asyncio import AsyncSession
from server.book.schemas.verse_schema import VerseCreate, VerseUpdate
from typing import List, Optional, Sequence
from sqlalchemy.future import select
from sqlalchemy.orm import joinedload


class VerseService:
    @staticmethod
    async def get(db: AsyncSession, verse_id: int) -> Optional[Verse]:
        result = await db.execute(select(Verse).where(Verse.id == verse_id))
        return result.scalars().first()

    @staticmethod
    async def get_multi(
        db: AsyncSession,
        book_id: Optional[int] = None,
        chapter_id: Optional[int] = None,
        order: Optional[int] = None,
        name: Optional[str] = None,
        ids: Optional[List[int]] = None,
        chapter_order: Optional[int] = None
    ) -> Sequence[Verse]:
        stmt = select(Verse)
        
        # Join with Chapter table if chapter_order filter is provided
        if chapter_order is not None:
            stmt = stmt.join(Chapter, Verse.chapter_id == Chapter.id)
            stmt = stmt.where(Chapter.order == chapter_order)
        
        if book_id is not None:
            stmt = stmt.where(Verse.book_id == book_id)
        if chapter_id is not None:
            stmt = stmt.where(Verse.chapter_id == chapter_id)
        if order is not None:
            stmt = stmt.where(Verse.order == order)
        if name is not None:
            stmt = stmt.where(Verse.name == name)
        if ids is not None:
            stmt = stmt.where(Verse.id.in_(ids))
        result = await db.execute(stmt)
        return result.scalars().all()

    @staticmethod
    async def create(db: AsyncSession, obj_in: VerseCreate) -> Verse:
        db_obj = Verse(**obj_in.model_dump())
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    @staticmethod
    async def update(db: AsyncSession, db_obj: Verse, obj_in: VerseUpdate) -> Verse:
        for field, value in obj_in.model_dump(exclude_unset=True).items():
            setattr(db_obj, field, value)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    @staticmethod
    async def remove(db: AsyncSession, verse_id: int) -> Optional[Verse]:
        result = await db.execute(select(Verse).where(Verse.id == verse_id))
        obj = result.scalars().first()
        if obj:
            await db.delete(obj)
            await db.commit()
        return obj


class VerseMapperService:
    @staticmethod
    async def get(db: AsyncSession, verse_mapper_id: int) -> Optional[VerseMapper]:
        result = await db.execute(select(VerseMapper).where(VerseMapper.id == verse_mapper_id))
        return result.scalars().first()

    @staticmethod
    async def get_multi(
        db: AsyncSession,
        from_verse_id: Optional[int] = None,
        to_verse_id: Optional[int] = None,
        ids: Optional[List[int]] = None
    ) -> Sequence[VerseMapper]:
        stmt = select(VerseMapper)
        if from_verse_id is not None:
            stmt = stmt.where(VerseMapper.from_verse_id == from_verse_id)
        if to_verse_id is not None:
            stmt = stmt.where(VerseMapper.to_verse_id == to_verse_id)
        if ids is not None:
            stmt = stmt.where(VerseMapper.id.in_(ids))
        result = await db.execute(stmt)
        return result.scalars().all()

    @staticmethod
    async def create(db: AsyncSession, obj_in) -> VerseMapper:
        db_obj = VerseMapper(**obj_in.model_dump())
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    @staticmethod
    async def update(db: AsyncSession, db_obj: VerseMapper, obj_in) -> VerseMapper:
        for field, value in obj_in.model_dump(exclude_unset=True).items():
            setattr(db_obj, field, value)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    @staticmethod
    async def remove(db: AsyncSession, verse_mapper_id: int) -> Optional[VerseMapper]:
        result = await db.execute(select(VerseMapper).where(VerseMapper.id == verse_mapper_id))
        obj = result.scalars().first()
        if obj:
            await db.delete(obj)
            await db.commit()
        return obj
