import pytest
from unittest.mock import patch, MagicMock
from sqlalchemy.ext.asyncio import AsyncSession

from server.core.celery.tasks import check_book_completion
from server.book.models.book import Book, Chapter, ChapterProgress, ReadingProgress
from server.user.models.user import User, UserTypeEnum
from server.core.postgres.setup_db import async_session
from tests.conftest import create_test_user_with_token, generate_unique_email, generate_unique_phone


@pytest.mark.asyncio
async def test_check_book_completion_all_chapters_read():
    """Test that ReadingProgress.is_completed is set to True when all chapters are read"""
    # Create test user
    email = generate_unique_email("testuser")
    phone = generate_unique_phone()
    async with async_session() as session:
        user, token = await create_test_user_with_token(
            session, email, phone, UserTypeEnum.student
        )

        # Create test book and chapters
        book = Book(name="Test Book", name_native="Test Book Native", code="gen")
        session.add(book)
        await session.commit()
        await session.refresh(book)
        
        chapter1 = Chapter(book_id=book.id, order=1, name="Chapter 1")
        chapter2 = Chapter(book_id=book.id, order=2, name="Chapter 2")
        session.add_all([chapter1, chapter2])
        await session.commit()
        await session.refresh(chapter1)
        await session.refresh(chapter2)

        # Create ReadingProgress (initially not completed)
        reading_progress = ReadingProgress(
            user_id=user.id,
            book_id=book.id,
            is_completed=False
        )
        session.add(reading_progress)
        await session.commit()
        await session.refresh(reading_progress)

        # Create ChapterProgress entries - mark all chapters as read
        progress1 = ChapterProgress(
            user_id=user.id,
            book_id=book.id,
            chapter_id=chapter1.id,
            is_read=True
        )
        progress2 = ChapterProgress(
            user_id=user.id,
            book_id=book.id,
            chapter_id=chapter2.id,
            is_read=True
        )
        session.add_all([progress1, progress2])
        await session.commit()

        # Run the background task
        result = check_book_completion(user.id, book.id)
        
        # Check that the task completed successfully
        assert "marked as completed" in result
        
        # Verify that ReadingProgress.is_completed is now True
        await session.refresh(reading_progress)
        assert reading_progress.is_completed is True


@pytest.mark.asyncio
async def test_check_book_completion_partial_chapters_read():
    """Test that ReadingProgress.is_completed remains False when not all chapters are read"""
    # Create test user
    email = generate_unique_email("testuser")
    phone = generate_unique_phone()
    async with async_session() as session:
        user, token = await create_test_user_with_token(
            session, email, phone, UserTypeEnum.student
        )

        # Create test book and chapters
        book = Book(name="Test Book", name_native="Test Book Native", code="gen")
        session.add(book)
        await session.commit()
        await session.refresh(book)
        
        chapter1 = Chapter(book_id=book.id, order=1, name="Chapter 1")
        chapter2 = Chapter(book_id=book.id, order=2, name="Chapter 2")
        session.add_all([chapter1, chapter2])
        await session.commit()
        await session.refresh(chapter1)
        await session.refresh(chapter2)

        # Create ReadingProgress (initially not completed)
        reading_progress = ReadingProgress(
            user_id=user.id,
            book_id=book.id,
            is_completed=False
        )
        session.add(reading_progress)
        await session.commit()
        await session.refresh(reading_progress)

        # Create ChapterProgress entries - mark only one chapter as read
        progress1 = ChapterProgress(
            user_id=user.id,
            book_id=book.id,
            chapter_id=chapter1.id,
            is_read=True
        )
        progress2 = ChapterProgress(
            user_id=user.id,
            book_id=book.id,
            chapter_id=chapter2.id,
            is_read=False
        )
        session.add_all([progress1, progress2])
        await session.commit()

        # Run the background task
        result = check_book_completion(user.id, book.id)
        
        # Check that the task completed successfully
        assert "completion status unchanged" in result
        
        # Verify that ReadingProgress.is_completed remains False
        await session.refresh(reading_progress)
        assert reading_progress.is_completed is False


@pytest.mark.asyncio
async def test_check_book_completion_no_reading_progress():
    """Test that task handles case when no ReadingProgress exists"""
    # Create test user
    email = generate_unique_email("testuser")
    phone = generate_unique_phone()
    async with async_session() as session:
        user, token = await create_test_user_with_token(
            session, email, phone, UserTypeEnum.student
        )

        # Create test book
        book = Book(name="Test Book", name_native="Test Book Native", code="gen")
        session.add(book)
        await session.commit()
        await session.refresh(book)

        # Run the background task without creating ReadingProgress
        result = check_book_completion(user.id, book.id)
        
        # Check that the task returns appropriate error message
        assert "No ReadingProgress found" in result


@pytest.mark.asyncio
async def test_check_book_completion_no_chapters():
    """Test that task handles case when book has no chapters"""
    # Create test user
    email = generate_unique_email("testuser")
    phone = generate_unique_phone()
    async with async_session() as session:
        user, token = await create_test_user_with_token(
            session, email, phone, UserTypeEnum.student
        )

        # Create test book (no chapters)
        book = Book(name="Test Book", name_native="Test Book Native", code="gen")
        session.add(book)
        await session.commit()
        await session.refresh(book)

        # Create ReadingProgress
        reading_progress = ReadingProgress(
            user_id=user.id,
            book_id=book.id,
            is_completed=False
        )
        session.add(reading_progress)
        await session.commit()

        # Run the background task
        result = check_book_completion(user.id, book.id)
        
        # Check that the task returns appropriate error message
        assert "No chapters found" in result


@pytest.mark.asyncio
async def test_check_book_completion_revert_to_incomplete():
    """Test that ReadingProgress.is_completed is set to False when chapters are marked as unread"""
    # Create test user
    email = generate_unique_email("testuser")
    phone = generate_unique_phone()
    async with async_session() as session:
        user, token = await create_test_user_with_token(
            session, email, phone, UserTypeEnum.student
        )

        # Create test book and chapters
        book = Book(name="Test Book", name_native="Test Book Native", code="gen")
        session.add(book)
        await session.commit()
        await session.refresh(book)
        
        chapter1 = Chapter(book_id=book.id, order=1, name="Chapter 1")
        chapter2 = Chapter(book_id=book.id, order=2, name="Chapter 2")
        session.add_all([chapter1, chapter2])
        await session.commit()
        await session.refresh(chapter1)
        await session.refresh(chapter2)

        # Create ReadingProgress (initially completed)
        reading_progress = ReadingProgress(
            user_id=user.id,
            book_id=book.id,
            is_completed=True
        )
        session.add(reading_progress)
        await session.commit()
        await session.refresh(reading_progress)

        # Create ChapterProgress entries - mark only one chapter as read
        progress1 = ChapterProgress(
            user_id=user.id,
            book_id=book.id,
            chapter_id=chapter1.id,
            is_read=True
        )
        progress2 = ChapterProgress(
            user_id=user.id,
            book_id=book.id,
            chapter_id=chapter2.id,
            is_read=False
        )
        session.add_all([progress1, progress2])
        await session.commit()

        # Run the background task
        result = check_book_completion(user.id, book.id)
        
        # Check that the task completed successfully
        assert "marked as not completed" in result
        
        # Verify that ReadingProgress.is_completed is now False
        await session.refresh(reading_progress)
        assert reading_progress.is_completed is False
