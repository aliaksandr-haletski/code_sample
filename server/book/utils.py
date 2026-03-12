from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from server.book.models.book import Verse, VerseMapper
from server.core.postgres.setup_db import get_session



async def create_verse_map(source_verse_id, target_verse_id, json_data, db: AsyncSession = Depends(get_session)):
    res = await db.execute(select(Verse).where(Verse.id == source_verse_id))
    source_verse = res.scalars().first()

    res = await db.execute(select(Verse).where(Verse.id == target_verse_id))
    target_verse = res.scalars().first()

    if source_verse and target_verse:
        db_obj = VerseMapper(
            from_verse_id=source_verse.id,
            to_verse_id=target_verse.id,
            json_data=json_data
        )
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
    else:
        raise Exception("No objects in db.")

    return db_obj
