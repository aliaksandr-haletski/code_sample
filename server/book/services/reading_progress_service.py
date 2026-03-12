from typing import List, Optional, Dict, Any, TYPE_CHECKING, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime
from sqlalchemy import select, and_

from server.book.mixins.reading_progress import ReadingProgressCRUD
from server.book.schemas.book_schema import ReadingProgressCreate, ReadingProgressUpdate, ReadingProgressRead
from server.book.models.book import ReadingProgress

if TYPE_CHECKING:
    from server.book.models.book import Chapter, Verse


class ReadingProgressService:
    """Service for managing reading progress"""

    @staticmethod
    async def create_progress(
        session: AsyncSession,
        user_id: int,
        progress_data: ReadingProgressCreate
    ) -> ReadingProgress:
        """Create a new reading progress entry or update existing one"""
        # book_id is now required, validate consistency with chapter/verse
        book_id = progress_data.book_id
        
        # Validate book_id consistency with chapter if last_read_chapter_id is provided
        if progress_data.last_read_chapter_id:
            from server.book.models.book import Chapter
            chapter_query = select(Chapter).where(Chapter.id == progress_data.last_read_chapter_id)
            chapter_result = await session.execute(chapter_query)
            chapter = chapter_result.scalars().first()
            if not chapter:
                from fastapi import HTTPException
                raise HTTPException(status_code=400, detail=f"Chapter with id {progress_data.last_read_chapter_id} not found")
            if chapter.book_id != book_id:
                from fastapi import HTTPException
                raise HTTPException(
                    status_code=400, 
                    detail=f"book_id {book_id} does not match chapter.book_id {chapter.book_id}"
                )
        
        # Validate book_id consistency with verse if last_read_verse_id is provided
        if progress_data.last_read_verse_id:
            from server.book.models.book import Verse
            verse_query = select(Verse).where(Verse.id == progress_data.last_read_verse_id)
            verse_result = await session.execute(verse_query)
            verse = verse_result.scalars().first()
            if not verse:
                from fastapi import HTTPException
                raise HTTPException(status_code=400, detail=f"Verse with id {progress_data.last_read_verse_id} not found")
            if verse.book_id != book_id:
                from fastapi import HTTPException
                raise HTTPException(
                    status_code=400, 
                    detail=f"book_id {book_id} does not match verse.book_id {verse.book_id}"
                )
            
            # Validate that verse belongs to chapter if both are provided
            if progress_data.last_read_chapter_id and verse.chapter_id != progress_data.last_read_chapter_id:
                from fastapi import HTTPException
                raise HTTPException(
                    status_code=400, 
                    detail=f"Verse {progress_data.last_read_verse_id} does not belong to chapter {progress_data.last_read_chapter_id}. Verse belongs to chapter {verse.chapter_id}"
                )
        
        # Check if progress already exists for this user and book
        existing_progress = await ReadingProgressCRUD.find_exact_progress(
            user_id, session, 
            book_id, 
            None,  # We don't check chapter_id for uniqueness
            None   # We don't check verse_id for uniqueness
        )
        
        if existing_progress:
            # Don't allow creating duplicate progress - user should update existing
            from fastapi import HTTPException
            raise HTTPException(
                status_code=400, 
                detail=f"Progress for this book already exists. Use GET /reading-progress/my/?book_id={book_id} to get current progress and PUT to update it."
            )
        
        # Create new progress (only if none exists for this book)
        progress_data_dict = progress_data.model_dump()
        
        # Set read_at to current time if not provided
        if not progress_data_dict.get('read_at'):
            progress_data_dict['read_at'] = datetime.now()
        
        # Prepare final dict for database storage
        progress_dict = progress_data_dict.copy()
        progress_dict['user_id'] = user_id  # Add user_id directly to final dict
        
        progress = await ReadingProgressCRUD.create_by_dict(progress_dict, session)
        # Calculate and set chapters read percentage
        return await ReadingProgressService.get_progress_with_percentage(session, progress)

    @staticmethod
    async def get_user_progress(
        session: AsyncSession,
        user_id: int,
        book_id: Optional[int] = None,
        is_completed: Optional[bool] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc"
    ) -> List[ReadingProgress]:
        """Get reading progress for a user with optional filters"""
        progress_list = await ReadingProgressCRUD.get_user_progress(
            user_id, session, book_id, is_completed, sort_by, sort_order
        )
        # Calculate chapters read percentage for each progress
        result = []
        for progress in progress_list:
            progress_with_percentage = await ReadingProgressService.get_progress_with_percentage(session, progress)
            result.append(progress_with_percentage)
        return result



    @staticmethod
    async def mark_as_read(
        session: AsyncSession,
        user_id: int,
        book_id: int,
        notes: Optional[str] = None
    ) -> ReadingProgress:
        """Mark reading progress for a book"""
        progress = await ReadingProgressCRUD.mark_as_read(
            user_id, session, book_id, notes
        )
        # Calculate and set chapters read percentage
        return await ReadingProgressService.get_progress_with_percentage(session, progress)

    @staticmethod
    async def update_progress(
        session: AsyncSession,
        progress_id: int,
        user_id: int,
        update_data: ReadingProgressUpdate
    ) -> ReadingProgress:
        """Update an existing reading progress entry"""
        # Verify the progress belongs to the user
        progress = await ReadingProgressCRUD.retrieve(progress_id, session)
        if progress.user_id != user_id:
            raise ValueError("You can only update your own reading progress")
        
        # Validate book_id consistency with chapter if last_read_chapter_id is provided
        if update_data.last_read_chapter_id is not None:
            from server.book.models.book import Chapter
            chapter_query = select(Chapter).where(Chapter.id == update_data.last_read_chapter_id)
            chapter_result = await session.execute(chapter_query)
            chapter = chapter_result.scalars().first()
            if not chapter:
                from fastapi import HTTPException
                raise HTTPException(status_code=400, detail=f"Chapter with id {update_data.last_read_chapter_id} not found")
            
            # If book_id is being updated, validate consistency
            if update_data.book_id is not None and chapter.book_id != update_data.book_id:
                from fastapi import HTTPException
                raise HTTPException(
                    status_code=400, 
                    detail=f"book_id {update_data.book_id} does not match chapter.book_id {chapter.book_id}"
                )
            # If book_id is not being updated, use existing progress.book_id for validation
            elif update_data.book_id is None and chapter.book_id != progress.book_id:
                from fastapi import HTTPException
                raise HTTPException(
                    status_code=400, 
                    detail=f"Cannot set last_read_chapter_id to {update_data.last_read_chapter_id} as it belongs to book_id {chapter.book_id}, but progress belongs to book_id {progress.book_id}"
                )
        
        # Validate book_id consistency with verse if last_read_verse_id is provided
        if update_data.last_read_verse_id is not None:
            from server.book.models.book import Verse
            verse_query = select(Verse).where(Verse.id == update_data.last_read_verse_id)
            verse_result = await session.execute(verse_query)
            verse = verse_result.scalars().first()
            if not verse:
                from fastapi import HTTPException
                raise HTTPException(status_code=400, detail=f"Verse with id {update_data.last_read_verse_id} not found")
            
            # If book_id is being updated, validate consistency
            if update_data.book_id is not None and verse.book_id != update_data.book_id:
                from fastapi import HTTPException
                raise HTTPException(
                    status_code=400, 
                    detail=f"book_id {update_data.book_id} does not match verse.book_id {verse.book_id}"
                )
            # If book_id is not being updated, use existing progress.book_id for validation
            elif update_data.book_id is None and verse.book_id != progress.book_id:
                from fastapi import HTTPException
                raise HTTPException(
                    status_code=400, 
                    detail=f"Cannot set last_read_verse_id to {update_data.last_read_verse_id} as it belongs to book_id {verse.book_id}, but progress belongs to book_id {progress.book_id}"
                )
            
            # Validate that verse belongs to chapter if both are provided
            if update_data.last_read_chapter_id is not None and verse.chapter_id != update_data.last_read_chapter_id:
                from fastapi import HTTPException
                raise HTTPException(
                    status_code=400, 
                    detail=f"Verse {update_data.last_read_verse_id} does not belong to chapter {update_data.last_read_chapter_id}. Verse belongs to chapter {verse.chapter_id}"
                )
        
        # Use custom update method to avoid unique constraint issues
        progress = await ReadingProgressService._custom_update_progress(session, progress_id, update_data)
        # Calculate and set chapters read percentage
        return await ReadingProgressService.get_progress_with_percentage(session, progress)

    @staticmethod
    async def delete_progress(
        session: AsyncSession,
        progress_id: int,
        user_id: int
    ) -> bool:
        """Delete a reading progress entry"""
        # Verify the progress belongs to the user
        progress = await ReadingProgressCRUD.retrieve(progress_id, session)
        if progress.user_id != user_id:
            raise ValueError("You can only delete your own reading progress")
        
        await ReadingProgressCRUD.delete(progress_id, session)
        return True

    @staticmethod
    async def _custom_update_progress(
        session: AsyncSession,
        progress_id: int,
        update_data: ReadingProgressUpdate
    ) -> ReadingProgress:
        """Custom update method that handles partial updates without unique constraint issues"""
        from sqlalchemy import update as sql_update
        
        # Get only the fields that are actually being updated
        update_dict = {}
        for field, value in update_data.model_dump().items():
            if value is not None:
                update_dict[field] = value
        
        if not update_dict:
            # No fields to update, return the existing progress
            return await ReadingProgressCRUD.retrieve(progress_id, session)
        
        # Use raw SQL update to avoid unique constraint issues
        from server.book.models.book import ReadingProgress
        stmt = (
            sql_update(ReadingProgress)
            .where(ReadingProgress.id == progress_id)
            .values(**update_dict)
        )
        
        await session.execute(stmt)
        await session.commit()
        
        # Return updated progress
        return await ReadingProgressCRUD.retrieve(progress_id, session)


    @staticmethod
    async def calculate_chapters_read_percentage_and_count(
        session: AsyncSession,
        user_id: int,
        book_id: int
    ) -> Tuple[float, int, int]:
        """Calculate percentage of chapters read for a specific book and user"""
        from server.book.models.book import Chapter, ChapterProgress
        
        # Get total number of chapters in the book
        total_chapters_query = select(Chapter).where(Chapter.book_id == book_id)
        total_chapters_result = await session.execute(total_chapters_query)
        total_chapters = total_chapters_result.scalars().all()
        total_count = len(total_chapters)
        
        if total_count == 0:
            return 0.0, 0, 0
        
        # Get number of read chapters
        read_chapters_query = select(ChapterProgress).where(
            and_(
                ChapterProgress.user_id == user_id,
                ChapterProgress.book_id == book_id,
                ChapterProgress.is_read == True
            )
        )
        read_chapters_result = await session.execute(read_chapters_query)
        read_chapters = read_chapters_result.scalars().all()
        read_count = len(read_chapters)
        
        # Calculate percentage
        percentage = (read_count / total_count) * 100
        return round(percentage, 2), read_count, total_count

    @staticmethod
    async def get_progress_with_percentage(
        session: AsyncSession,
        progress: 'ReadingProgress'
    ) -> 'ReadingProgress':
        """Get reading progress with calculated chapters read percentage"""
        if progress.book_id and progress.user_id:
            percentage, read_count, total_count = await ReadingProgressService.calculate_chapters_read_percentage_and_count(
                session, progress.user_id, progress.book_id
            )
            # Set the percentage on the progress object
            progress._chapters_read_percentage = percentage
            progress._chapters_read_count = read_count
            progress._chapters_total_count = total_count

        return progress

    @staticmethod
    async def get_student_progress_for_mentor(
        session: AsyncSession,
        mentor_id: int,
        student_id: int,
        book_id: Optional[int] = None,
        is_completed: Optional[bool] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc"
    ) -> List[ReadingProgress]:
        """Get reading progress for a student, accessible only by their mentor"""
        from server.user.models.user import StudentMentor
        from sqlalchemy import select, and_, or_
        
        # Check if mentor-student relationship exists and is active
        relationship_query = select(StudentMentor).where(
            and_(
                StudentMentor.mentor_id == mentor_id,
                StudentMentor.student_id == student_id,
                StudentMentor.is_active == True
            )
        )
        relationship_result = await session.execute(relationship_query)
        relationship = relationship_result.scalar_one_or_none()
        
        if not relationship:
            raise ValueError("Access denied. You are not the mentor of this student or the relationship is not active.")
        
        # Get student's reading progress
        progress_list = await ReadingProgressCRUD.get_user_progress(
            student_id, session, book_id, is_completed, sort_by, sort_order
        )
        
        # Calculate chapters read percentage for each progress
        result = []
        for progress in progress_list:
            progress_with_percentage = await ReadingProgressService.get_progress_with_percentage(session, progress)
            result.append(progress_with_percentage)
        return result


