from typing import List, Optional
from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from server.core.postgres.mixins.crud import CRUDMixin
from server.book.models.book import ReadingProgress
from server.book.schemas.book_schema import ReadingProgressCreate, ReadingProgressUpdate


class ReadingProgressCRUD(CRUDMixin):
    table = ReadingProgress
    create_scheme = ReadingProgressCreate
    update_scheme = ReadingProgressUpdate

    @classmethod
    async def get_user_progress(
        cls,
        user_id: int,
        session: AsyncSession,
        book_id: Optional[int] = None,
        is_completed: Optional[bool] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc"
    ) -> List[ReadingProgress]:
        """Get reading progress for a specific user with optional filters"""
        from sqlalchemy import desc, asc
        
        conditions = [ReadingProgress.user_id == user_id]
        
        if book_id is not None:
            conditions.append(ReadingProgress.book_id == book_id)
        if is_completed is not None:
            conditions.append(ReadingProgress.is_completed == is_completed)
        
        query = (
            select(ReadingProgress)
            .where(and_(*conditions))
            .options(
                selectinload(ReadingProgress.book),
                selectinload(ReadingProgress.last_read_chapter),
                selectinload(ReadingProgress.last_read_verse)
            )
        )
        
        # Apply sorting
        sort_field = getattr(ReadingProgress, sort_by, None)
        if sort_field is None:
            # Default to created_at if sort_by is invalid
            sort_field = ReadingProgress.created_at
        
        if sort_order == "asc":
            # Handle nulls for read_at field
            if sort_by == "read_at":
                query = query.order_by(sort_field.asc().nulls_last())
            else:
                query = query.order_by(asc(sort_field))
        else:
            # Default to desc
            if sort_by == "read_at":
                query = query.order_by(sort_field.desc().nulls_last())
            else:
                query = query.order_by(desc(sort_field))
        
        result = await session.execute(query)
        return result.scalars().all()

    @classmethod
    async def find_exact_progress(
        cls,
        user_id: int,
        session: AsyncSession,
        book_id: Optional[int] = None,
        chapter_id: Optional[int] = None,
        verse_id: Optional[int] = None
    ) -> Optional[ReadingProgress]:
        """Find reading progress for user and book (one progress per book per user)"""
        conditions = [ReadingProgress.user_id == user_id]
        
        # Only check book_id for uniqueness (one progress per book per user)
        if book_id is not None:
            conditions.append(ReadingProgress.book_id == book_id)
        else:
            conditions.append(ReadingProgress.book_id.is_(None))
        
        query = select(ReadingProgress).where(and_(*conditions))
        result = await session.execute(query)
        return result.scalars().first()

    @classmethod
    async def mark_as_read(
        cls,
        user_id: int,
        session: AsyncSession,
        book_id: int,
        notes: Optional[str] = None
    ) -> ReadingProgress:
        """Mark reading progress for a book"""
        # Check if progress already exists
        existing_progress = await cls.get_user_progress(
            user_id, session, book_id=book_id
        )
        
        if existing_progress:
            # Update existing progress
            progress = existing_progress[0]
            progress.is_completed = True
            progress.notes = notes or progress.notes
            await session.commit()
            await session.refresh(progress)
            return progress
        else:
            # Create new progress
            progress_data = ReadingProgressCreate(
                book_id=book_id,
                is_completed=True,
                notes=notes
            )
            return await cls.create(progress_data, session)


