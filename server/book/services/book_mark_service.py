from typing import Optional, Sequence, List
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from server.book.models.book import BookMark, Verse
from server.book.schemas.book_mark_schema import BookMarkCreate, BookMarkUpdate


class BookMarkService:
    @staticmethod
    async def get(db: AsyncSession, bookmark_id: int = None, bookmark_uid: UUID = None) -> Optional[BookMark]:
        """Get bookmark by ID"""
        if bookmark_id:
            result = await db.execute(select(BookMark).where(BookMark.id == bookmark_id))
        elif bookmark_uid:
            result = await db.execute(select(BookMark).where(BookMark.uid == bookmark_uid))
        else:
            raise Exception("Either bookmark_id or bookmark_uid must be provided")

        bookmark = result.scalars().first()
        return bookmark

    @staticmethod
    async def get_multi(db: AsyncSession, user_id: int = None, book_id: int = None, chapter_id: int = None, verse_id: int = None, ids: Optional[List[int]] = None) -> Sequence[BookMark]:
        """Get multiple bookmarks with filters"""
        stmt = select(BookMark)
        
        # Apply filters
        if user_id is not None:
            stmt = stmt.where(BookMark.user_id == user_id)
        if book_id is not None:
            stmt = stmt.where(BookMark.book_id == book_id)
        if chapter_id is not None:
            stmt = stmt.where(BookMark.chapter_id == chapter_id)
        if verse_id is not None:
            stmt = stmt.where(BookMark.verse_id == verse_id)
        if ids is not None:
            stmt = stmt.where(BookMark.id.in_(ids))
        
        # Sort by created_at in descending order (newest first)
        stmt = stmt.order_by(BookMark.created_at.desc())
        result = await db.execute(stmt)
        return result.scalars().all()

    @staticmethod
    async def create(db: AsyncSession, bookmark_data: BookMarkCreate) -> BookMark:
        """Create new bookmark"""
        data = bookmark_data.model_dump()
        
        # Validate text length
        validate_bookmark_text_length(data)
        
        # Validate verse_id if it's provided
        if data.get('verse_id') is not None:
            verse_result = await db.execute(select(Verse).where(Verse.id == data['verse_id']))
            verse = verse_result.scalars().first()
            if not verse:
                raise ValueError(f"Verse with id {data['verse_id']} does not exist")
        
        bookmark = BookMark(**data)
        db.add(bookmark)
        await db.commit()
        await db.refresh(bookmark)
        return bookmark

    @staticmethod
    async def update(db: AsyncSession, bookmark_id: int = None, bookmark_uid: UUID = None, bookmark_data: BookMarkUpdate = None) -> Optional[BookMark]:
        """Update bookmark"""
        if bookmark_id:
            result = await db.execute(select(BookMark).where(BookMark.id == bookmark_id))
        elif bookmark_uid:
            result = await db.execute(select(BookMark).where(BookMark.uid == bookmark_uid))
        else:
            raise Exception("Either bookmark_id or bookmark_uid must be provided")
        
        bookmark = result.scalars().first()
        if not bookmark:
            return None
        
        update_data = bookmark_data.model_dump(exclude_unset=True) if bookmark_data else {}
        
        # Validate text length if text is being updated
        if 'text' in update_data:
            validate_bookmark_text_length(update_data)
        
        # Validate verse_id if it's being updated
        if 'verse_id' in update_data and update_data['verse_id'] is not None:
            verse_result = await db.execute(select(Verse).where(Verse.id == update_data['verse_id']))
            verse = verse_result.scalars().first()
            if not verse:
                raise ValueError(f"Verse with id {update_data['verse_id']} does not exist")
        
        for field, value in update_data.items():
            setattr(bookmark, field, value)
        
        await db.commit()
        await db.refresh(bookmark)
        return bookmark

    @staticmethod
    async def delete(db: AsyncSession, bookmark_id: int = None, bookmark_uid: UUID = None) -> bool:
        """Delete bookmark"""
        if bookmark_id:
            result = await db.execute(select(BookMark).where(BookMark.id == bookmark_id))
        elif bookmark_uid:
            result = await db.execute(select(BookMark).where(BookMark.uid == bookmark_uid))
        else:
            raise Exception("Either bookmark_id or bookmark_uid must be provided")
        
        bookmark = result.scalars().first()
        if not bookmark:
            return False
        
        await db.delete(bookmark)
        await db.commit()
        return True


def validate_bookmark_text_length(data: dict) -> None:
    """
    Validate bookmark text field length
    
    Args:
        data: Dictionary with bookmark data
        
    Raises:
        ValueError: If validation fails
    """
    MAX_TEXT_LENGTH = 2000
    
    text = data.get('text')
    if text is not None:
        if not isinstance(text, str):
            raise ValueError("Text must be a string")
        if len(text) > MAX_TEXT_LENGTH:
            raise ValueError(f"Text must not exceed {MAX_TEXT_LENGTH} characters. Current length: {len(text)}")
