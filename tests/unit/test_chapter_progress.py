import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from unittest.mock import patch, MagicMock

from server.book.models.book import Book, Chapter, ChapterProgress, ReadingProgress
from server.user.models.user import User, UserTypeEnum
from server.core.postgres.setup_db import async_session
from tests.conftest import create_test_user_with_token, generate_unique_email, generate_unique_phone


@pytest.mark.asyncio
async def test_create_chapter_progress_success(async_api_client: AsyncClient):
    """Test successful creation of chapter progress"""
    # Create test user and get token
    email = generate_unique_email("testuser")
    phone = generate_unique_phone()
    async with async_session() as session:
        user, token = await create_test_user_with_token(
            session, email, phone, UserTypeEnum.student
        )

        # Create test book and chapter
        book = Book(name="Test Book", name_native="Test Book Native", code="gen")
        session.add(book)
        await session.commit()
        await session.refresh(book)
        
        chapter = Chapter(book_id=book.id, order=1, name="Chapter 1")
        session.add(chapter)
        await session.commit()
        await session.refresh(chapter)

        # Create chapter progress
        progress_data = {
            "book_id": book.id,
            "chapter_id": chapter.id,
            "is_read": True
        }

        with patch('server.core.celery.tasks.check_book_completion.delay') as mock_task:
            response = await async_api_client.post(
                "/api/v1/chapter-progress/",
                json=progress_data,
                headers={"Authorization": f"Bearer {token}"}
            )

            assert response.status_code == 200
            data = response.json()
            assert data["book_id"] == book.id
            assert data["chapter_id"] == chapter.id
            assert data["is_read"] is True
            assert data["user_id"] == user.id
            
            # Verify that background task was triggered
            mock_task.assert_called_once_with(user.id, book.id)


@pytest.mark.asyncio
async def test_update_chapter_progress_success(async_api_client: AsyncClient):
    """Test successful update of chapter progress"""
    # Create test user and get token
    email = generate_unique_email("testuser")
    phone = generate_unique_phone()
    async with async_session() as session:
        user, token = await create_test_user_with_token(
            session, email, phone, UserTypeEnum.student
        )

        # Create test book and chapter
        book = Book(name="Test Book", name_native="Test Book Native", code="gen")
        session.add(book)
        await session.commit()
        await session.refresh(book)
        
        chapter = Chapter(book_id=book.id, order=1, name="Chapter 1")
        session.add(chapter)
        await session.commit()
        await session.refresh(chapter)

        # Create initial chapter progress
        progress = ChapterProgress(
            user_id=user.id,
            book_id=book.id,
            chapter_id=chapter.id,
            is_read=False
        )
        session.add(progress)
        await session.commit()
        await session.refresh(progress)

        # Update chapter progress
        update_data = {
            "is_read": True
        }

        with patch('server.core.celery.tasks.check_book_completion.delay') as mock_task:
            response = await async_api_client.patch(
                f"/api/v1/chapter-progress/{progress.id}/",
                json=update_data,
                headers={"Authorization": f"Bearer {token}"}
            )

            assert response.status_code == 200
            data = response.json()
            assert data["is_read"] is True
            
            # Verify that background task was triggered
            mock_task.assert_called_once_with(user.id, book.id)


@pytest.mark.asyncio
async def test_mark_chapter_as_read_success(async_api_client: AsyncClient):
    """Test successful marking of chapter as read"""
    # Create test user and get token
    email = generate_unique_email("testuser")
    phone = generate_unique_phone()
    async with async_session() as session:
        user, token = await create_test_user_with_token(
            session, email, phone, UserTypeEnum.student
        )

        # Create test book and chapter
        book = Book(name="Test Book", name_native="Test Book Native", code="gen")
        session.add(book)
        await session.commit()
        await session.refresh(book)
        
        chapter = Chapter(book_id=book.id, order=1, name="Chapter 1")
        session.add(chapter)
        await session.commit()
        await session.refresh(chapter)

        # Mark chapter as read
        with patch('server.core.celery.tasks.check_book_completion.delay') as mock_task:
            response = await async_api_client.post(
                f"/api/v1/chapter-progress/mark-read/?book_id={book.id}&chapter_id={chapter.id}",
                headers={"Authorization": f"Bearer {token}"}
            )

            assert response.status_code == 200
            data = response.json()
            assert data["is_read"] is True
            
            # Verify that background task was triggered
            mock_task.assert_called_once_with(user.id, book.id)


@pytest.mark.asyncio
async def test_mark_chapter_as_unread_success(async_api_client: AsyncClient):
    """Test successful marking of chapter as unread"""
    # Create test user and get token
    email = generate_unique_email("testuser")
    phone = generate_unique_phone()
    async with async_session() as session:
        user, token = await create_test_user_with_token(
            session, email, phone, UserTypeEnum.student
        )

        # Create test book and chapter
        book = Book(name="Test Book", name_native="Test Book Native", code="gen")
        session.add(book)
        await session.commit()
        await session.refresh(book)
        
        chapter = Chapter(book_id=book.id, order=1, name="Chapter 1")
        session.add(chapter)
        await session.commit()
        await session.refresh(chapter)

        # Mark chapter as unread
        with patch('server.core.celery.tasks.check_book_completion.delay') as mock_task:
            response = await async_api_client.post(
                f"/api/v1/chapter-progress/mark-unread/?book_id={book.id}&chapter_id={chapter.id}",
                headers={"Authorization": f"Bearer {token}"}
            )

            assert response.status_code == 200
            data = response.json()
            assert data["is_read"] is False
            
            # Verify that background task was triggered
            mock_task.assert_called_once_with(user.id, book.id)


@pytest.mark.asyncio
async def test_chapter_progress_validation_error(async_api_client: AsyncClient):
    """Test validation error when chapter doesn't belong to book"""
    # Create test user and get token
    email = generate_unique_email("testuser")
    phone = generate_unique_phone()
    async with async_session() as session:
        user, token = await create_test_user_with_token(
            session, email, phone, UserTypeEnum.student
        )

        # Create two test books
        book1 = Book(name="Test Book 1", name_native="Test Book 1 Native", code="exo")
        book2 = Book(name="Test Book 2", name_native="Test Book 2 Native", code="lev")
        session.add_all([book1, book2])
        await session.commit()
        await session.refresh(book1)
        await session.refresh(book2)
        
        # Create chapter that belongs to book2
        chapter = Chapter(book_id=book2.id, order=1, name="Chapter 1")
        session.add(chapter)
        await session.commit()
        await session.refresh(chapter)

        # Try to create chapter progress with book1 but chapter from book2
        progress_data = {
            "book_id": book1.id,      # Wrong book!
            "chapter_id": chapter.id,  # Chapter belongs to book2
            "is_read": True
        }

        response = await async_api_client.post(
            "/api/v1/chapter-progress/",
            json=progress_data,
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 400
        data = response.json()
        assert "does not belong to book" in data["detail"]


@pytest.mark.asyncio
async def test_get_chapter_progress_with_filters(async_api_client: AsyncClient):
    """Test getting chapter progress with filters"""
    # Create test user and get token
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

        # Create chapter progress entries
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

        # Test filter by book_id
        response = await async_api_client.get(
            f"/api/v1/chapter-progress/?book_id={book.id}",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2

        # Test filter by both book_id and chapter_id (API requires both for chapter_id filter)
        response = await async_api_client.get(
            f"/api/v1/chapter-progress/?book_id={book.id}&chapter_id={chapter1.id}",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["chapter_id"] == chapter1.id

