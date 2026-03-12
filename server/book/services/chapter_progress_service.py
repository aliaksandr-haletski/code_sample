from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime
from sqlalchemy import select, and_
from sqlalchemy.exc import IntegrityError

from server.book.schemas.book_schema import ChapterProgressCreate, ChapterProgressUpdate, ChapterProgressRead
from server.book.models.book import ChapterProgress, Chapter
from server.core.celery.tasks import check_book_completion


class ChapterProgressService:
    """Service for managing chapter progress"""

    @staticmethod
    def _trigger_book_completion_check(user_id: int, book_id: int):
        """Trigger background task to check if book is completed"""
        try:
            check_book_completion.delay(user_id, book_id)
        except Exception as e:
            # Log error but don't fail the main operation
            print(f"Failed to trigger book completion check: {e}")

    @staticmethod
    async def create_or_update_progress(
        session: AsyncSession,
        user_id: int,
        progress_data: ChapterProgressCreate
    ) -> ChapterProgress:
        """Create a new chapter progress entry or update existing one"""
        # Validate that chapter exists and belongs to the specified book
        chapter_query = select(Chapter).where(Chapter.id == progress_data.chapter_id)
        chapter_result = await session.execute(chapter_query)
        chapter = chapter_result.scalars().first()
        
        if not chapter:
            from fastapi import HTTPException
            raise HTTPException(status_code=400, detail=f"Chapter with id {progress_data.chapter_id} not found")
        
        if chapter.book_id != progress_data.book_id:
            from fastapi import HTTPException
            raise HTTPException(
                status_code=400, 
                detail=f"Chapter {progress_data.chapter_id} does not belong to book {progress_data.book_id}"
            )
        
        # Check if progress already exists for this user, book, and chapter
        existing_progress = await ChapterProgressService.get_progress(
            session, user_id, progress_data.book_id, progress_data.chapter_id
        )
        
        if existing_progress:
            # Update existing progress
            update_data = ChapterProgressUpdate(
                is_read=progress_data.is_read,
                read_at=progress_data.read_at or datetime.now() if progress_data.is_read else None
            )
            result = await ChapterProgressService.update_progress(
                session, existing_progress.id, user_id, update_data
            )
        else:
            # Create new progress
            try:
                progress_data_dict = progress_data.model_dump()
                progress_data_dict['user_id'] = user_id
                
                # Set read_at to current time if not provided and is_read is True
                if progress_data.is_read and not progress_data_dict.get('read_at'):
                    progress_data_dict['read_at'] = datetime.now()
                
                progress = ChapterProgress(**progress_data_dict)
                session.add(progress)
                await session.commit()
                await session.refresh(progress)
                result = progress
            except IntegrityError as e:
                # Handle race condition - another request might have created the same progress
                if "uq_user_book_chapter_progress" in str(e) or "duplicate key value violates unique constraint" in str(e):
                    # Rollback and try to get the existing progress
                    await session.rollback()
                    existing_progress = await ChapterProgressService.get_progress(
                        session, user_id, progress_data.book_id, progress_data.chapter_id
                    )
                    if existing_progress:
                        # Update existing progress instead
                        update_data = ChapterProgressUpdate(
                            is_read=progress_data.is_read,
                            read_at=progress_data.read_at or datetime.now() if progress_data.is_read else None
                        )
                        result = await ChapterProgressService.update_progress(
                            session, existing_progress.id, user_id, update_data
                        )
                    else:
                        # If we still can't find it, re-raise the original error
                        raise
                else:
                    # Re-raise other integrity errors
                    raise
        
        # Trigger background task to check book completion
        ChapterProgressService._trigger_book_completion_check(user_id, progress_data.book_id)
        
        return result

    @staticmethod
    async def get_progress(
        session: AsyncSession,
        user_id: int,
        book_id: int,
        chapter_id: int
    ) -> Optional[ChapterProgress]:
        """Get chapter progress for a specific user, book, and chapter"""
        query = select(ChapterProgress).where(
            and_(
                ChapterProgress.user_id == user_id,
                ChapterProgress.book_id == book_id,
                ChapterProgress.chapter_id == chapter_id
            )
        )
        result = await session.execute(query)
        return result.scalars().first()

    @staticmethod
    async def get_book_progress(
        session: AsyncSession,
        user_id: int,
        book_id: int
    ) -> List[ChapterProgress]:
        """Get all chapter progress for a user and book"""
        query = select(ChapterProgress).where(
            and_(
                ChapterProgress.user_id == user_id,
                ChapterProgress.book_id == book_id
            )
        ).order_by(ChapterProgress.chapter_id)
        result = await session.execute(query)
        return result.scalars().all()

    @staticmethod
    async def update_progress(
        session: AsyncSession,
        progress_id: int,
        user_id: int,
        update_data: ChapterProgressUpdate
    ) -> ChapterProgress:
        """Update an existing chapter progress entry"""
        # Verify the progress belongs to the user
        progress = await ChapterProgressService.get_progress_by_id(session, progress_id)
        if not progress:
            from fastapi import HTTPException
            raise HTTPException(status_code=404, detail="Chapter progress not found")
        
        if progress.user_id != user_id:
            raise ValueError("You can only update your own chapter progress")
        
        # Update fields
        update_dict = update_data.model_dump(exclude_unset=True)
        for field, value in update_dict.items():
            setattr(progress, field, value)
        
        # Set read_at to current time if is_read is being set to True and read_at is not provided
        if update_data.is_read is True and update_data.read_at is None:
            progress.read_at = datetime.now()
        
        await session.commit()
        await session.refresh(progress)
        
        # Trigger background task to check book completion
        ChapterProgressService._trigger_book_completion_check(user_id, progress.book_id)
        
        return progress

    @staticmethod
    async def get_progress_by_id(
        session: AsyncSession,
        progress_id: int
    ) -> Optional[ChapterProgress]:
        """Get chapter progress by ID"""
        query = select(ChapterProgress).where(ChapterProgress.id == progress_id)
        result = await session.execute(query)
        return result.scalars().first()

    @staticmethod
    async def delete_progress(
        session: AsyncSession,
        progress_id: int,
        user_id: int
    ) -> bool:
        """Delete a chapter progress entry"""
        # Verify the progress belongs to the user
        progress = await ChapterProgressService.get_progress_by_id(session, progress_id)
        if not progress:
            from fastapi import HTTPException
            raise HTTPException(status_code=404, detail="Chapter progress not found")
        
        if progress.user_id != user_id:
            raise ValueError("You can only delete your own chapter progress")
        
        await session.delete(progress)
        await session.commit()
        return True

    @staticmethod
    async def mark_chapter_as_read(
        session: AsyncSession,
        user_id: int,
        book_id: int,
        chapter_id: int
    ) -> ChapterProgress:
        """Mark a chapter as read"""
        progress_data = ChapterProgressCreate(
            book_id=book_id,
            chapter_id=chapter_id,
            is_read=True,
            read_at=datetime.now()
        )
        return await ChapterProgressService.create_or_update_progress(
            session, user_id, progress_data
        )

    @staticmethod
    async def mark_chapter_as_unread(
        session: AsyncSession,
        user_id: int,
        book_id: int,
        chapter_id: int
    ) -> ChapterProgress:
        """Mark a chapter as unread"""
        progress_data = ChapterProgressCreate(
            book_id=book_id,
            chapter_id=chapter_id,
            is_read=False,
            read_at=None
        )
        return await ChapterProgressService.create_or_update_progress(
            session, user_id, progress_data
        )
