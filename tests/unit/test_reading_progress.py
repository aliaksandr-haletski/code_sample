from datetime import timezone
import pytest
from httpx import AsyncClient
from datetime import datetime, timedelta

from server.book.models.book import Book, Chapter, Verse, ReadingProgress
from server.user.enums.user_enums import UserTypeEnum
from server.core.postgres.setup_db import async_session
from tests.conftest import generate_unique_email, generate_unique_phone, create_test_user_with_token


@pytest.mark.asyncio
async def test_create_reading_progress_success(async_api_client: AsyncClient):
    """Test successful creation of reading progress"""
    # Create test user and get token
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
        
        # Create reading progress
        progress_data = {
            "book_id": book.id,
            "is_completed": True,
            "notes": "Test reading progress"
        }
        
        response = await async_api_client.post(
            "/api/v1/reading-progress/",
            json=progress_data,
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["book_id"] == book.id
        assert data["user_id"] == user.id
        assert data["is_completed"] is True
        assert data["notes"] == "Test reading progress"


@pytest.mark.asyncio
async def test_create_reading_progress_verse_chapter_validation_error(async_api_client: AsyncClient):
    """Test validation error when verse doesn't belong to chapter"""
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
        
        # Create verse that belongs to chapter1
        verse = Verse(book_id=book.id, chapter_id=chapter1.id, number=1, name="Test verse", order=1)
        session.add(verse)
        await session.commit()
        await session.refresh(verse)
    
        # Try to create reading progress with verse from chapter1 but last_read_chapter_id=chapter2
        progress_data = {
            "book_id": book.id,
            "last_read_chapter_id": chapter2.id,  # Wrong chapter
            "last_read_verse_id": verse.id,       # Verse belongs to chapter1
            "is_completed": True
        }
        
        response = await async_api_client.post(
            "/api/v1/reading-progress/",
            json=progress_data,
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 400
        data = response.json()
        assert "does not belong to chapter" in data["detail"]


@pytest.mark.asyncio
async def test_create_reading_progress_chapter_book_validation_error(async_api_client: AsyncClient):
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
        
        # Try to create reading progress with book1 but last_read_chapter_id from book2
        progress_data = {
            "book_id": book1.id,      # Wrong book!
            "last_read_chapter_id": chapter.id,  # Chapter belongs to book2
            "is_completed": True
        }
        
        response = await async_api_client.post(
            "/api/v1/reading-progress/",
            json=progress_data,
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 400
        data = response.json()
        assert "book_id" in data["detail"]
        assert "does not match chapter.book_id" in data["detail"]
        assert str(book1.id) in data["detail"]
        assert str(book2.id) in data["detail"]


@pytest.mark.asyncio
async def test_get_reading_progress_success(async_api_client: AsyncClient):
    """Test successful retrieval of reading progress"""
    # Create test user and get token
    email = generate_unique_email("testuser")
    phone = generate_unique_phone()
    async with async_session() as session:
        user, token = await create_test_user_with_token(
            session, email, phone, UserTypeEnum.student
        )
        
        # Create test book and progress
        book = Book(name="Test Book", name_native="Test Book Native", code="gen")
        session.add(book)
        await session.commit()
        await session.refresh(book)
        
        progress = ReadingProgress(
            user_id=user.id,
            book_id=book.id,
            is_completed=True,
            notes="Test progress"
        )
        session.add(progress)
        await session.commit()
    
        # Get reading progress
        response = await async_api_client.get(
            "/api/v1/reading-progress/my/",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert len(data["items"]) == 1
        assert data["items"][0]["book_id"] == book.id
        assert data["items"][0]["user_id"] == user.id
        assert data["items"][0]["is_completed"] is True


@pytest.mark.asyncio
async def test_update_reading_progress_success(async_api_client: AsyncClient):
    """Test successful update of reading progress"""
    # Create test user and get token
    email = generate_unique_email("testuser")
    phone = generate_unique_phone()
    async with async_session() as session:
        user, token = await create_test_user_with_token(
            session, email, phone, UserTypeEnum.student
        )
        
        # Create test book and progress
        book = Book(name="Test Book", name_native="Test Book Native", code="gen")
        session.add(book)
        await session.commit()
        await session.refresh(book)
        
        progress = ReadingProgress(
            user_id=user.id,
            book_id=book.id,
            is_completed=False,
            notes="Initial notes"
        )
        session.add(progress)
        await session.commit()
        await session.refresh(progress)
    
        # Update progress
        update_data = {
            "is_completed": True,
            "notes": "Updated notes"
        }
        
        response = await async_api_client.patch(
            f"/api/v1/reading-progress/{progress.id}/",
            json=update_data,
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == progress.id
        assert data["is_completed"] is True
        assert data["notes"] == "Updated notes"


@pytest.mark.asyncio
async def test_update_reading_progress_chapter_book_validation_error(async_api_client: AsyncClient):
    """Test validation error when updating with chapter that doesn't belong to book"""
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
        
        # Create reading progress for book1
        progress = ReadingProgress(
            user_id=user.id,
            book_id=book1.id,
            is_completed=False
        )
        session.add(progress)
        await session.commit()
        await session.refresh(progress)
        
        # Try to update with chapter from book2
        update_data = {
            "last_read_chapter_id": chapter.id  # Chapter belongs to book2, not book1
        }
        
        response = await async_api_client.patch(
            f"/api/v1/reading-progress/{progress.id}/",
            json=update_data,
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 400
        data = response.json()
        assert "Cannot set last_read_chapter_id to" in data["detail"]


@pytest.mark.asyncio
async def test_update_reading_progress_verse_book_validation_error(async_api_client: AsyncClient):
    """Test validation error when updating with verse that doesn't belong to book"""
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
        
        # Create verse that belongs to book2
        verse = Verse(book_id=book2.id, number=1, name="Test verse", order=1)
        session.add(verse)
        await session.commit()
        await session.refresh(verse)
        
        # Create reading progress for book1
        progress = ReadingProgress(
            user_id=user.id,
            book_id=book1.id,
            is_completed=False
        )
        session.add(progress)
        await session.commit()
        await session.refresh(progress)
        
        # Try to update with verse from book2
        update_data = {
            "last_read_verse_id": verse.id  # Verse belongs to book2, not book1
        }
        
        response = await async_api_client.patch(
            f"/api/v1/reading-progress/{progress.id}/",
            json=update_data,
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 400
        data = response.json()
        assert "Cannot set last_read_verse_id to" in data["detail"]


@pytest.mark.asyncio
async def test_create_reading_progress_verse_book_validation_error(async_api_client: AsyncClient):
    """Test validation error when verse doesn't belong to book"""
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
        
        # Create verse that belongs to book2
        verse = Verse(book_id=book2.id, number=1, name="Test verse", order=1)
        session.add(verse)
        await session.commit()
        await session.refresh(verse)
        
        # Try to create reading progress with book1 but last_read_verse_id from book2
        progress_data = {
            "book_id": book1.id,      # Wrong book!
            "last_read_verse_id": verse.id,     # Verse belongs to book2
            "is_completed": True
        }
        
        response = await async_api_client.post(
            "/api/v1/reading-progress/",
            json=progress_data,
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 400
        data = response.json()
        assert "book_id" in data["detail"]
        assert "does not match verse.book_id" in data["detail"]
        assert str(book1.id) in data["detail"]
        assert str(book2.id) in data["detail"]


@pytest.mark.asyncio
async def test_delete_reading_progress_success(async_api_client: AsyncClient):
    """Test successful deletion of reading progress"""
    # Create test user and get token
    email = generate_unique_email("testuser")
    phone = generate_unique_phone()
    async with async_session() as session:
        user, token = await create_test_user_with_token(
            session, email, phone, UserTypeEnum.student
        )
        
        # Create test book and progress
        book = Book(name="Test Book", name_native="Test Book Native", code="gen")
        session.add(book)
        await session.commit()
        await session.refresh(book)
        
        progress = ReadingProgress(
            user_id=user.id,
            book_id=book.id,
            is_completed=True
        )
        session.add(progress)
        await session.commit()
        await session.refresh(progress)
    
        # Delete progress
        response = await async_api_client.delete(
            f"/api/v1/reading-progress/{progress.id}/",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Reading progress deleted successfully"
timezone

@pytest.mark.asyncio
async def test_get_reading_progress_sort_by_read_at(async_api_client: AsyncClient):
    """Test sorting reading progress by read_at field"""
    # Create test user and get token
    email = generate_unique_email("testuser")
    phone = generate_unique_phone()
    
    async with async_session() as session:
        user, token = await create_test_user_with_token(
            session, email, phone, UserTypeEnum.student
        )
        
        # Create test books
        book1 = Book(name="Test Book 1", name_native="Test Book 1 Native", code="gen")
        book2 = Book(name="Test Book 2", name_native="Test Book 2 Native", code="exo")
        session.add_all([book1, book2])
        await session.commit()
        await session.refresh(book1)
        await session.refresh(book2)
        
        # Create reading progress entries with different read_at times
        now = datetime.now()
        progress1 = ReadingProgress(
            user_id=user.id,
            book_id=book1.id,
            is_completed=True,
            read_at=now - timedelta(days=2)  # Older read_at
        )
        progress2 = ReadingProgress(
            user_id=user.id,
            book_id=book2.id,
            is_completed=True,
            read_at=now - timedelta(days=1)  # Newer read_at
        )
        session.add_all([progress1, progress2])
        await session.commit()
        
        # Test sorting by read_at ascending
        response = await async_api_client.get(
            "/api/v1/reading-progress/my/",
            params={"sort_by": "read_at", "sort_order": "asc"},
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert len(data["items"]) == 2
        
        # Check that progress1 (older read_at) comes first
        assert data["items"][0]["book_id"] == book1.id
        assert data["items"][1]["book_id"] == book2.id
        
        # Test sorting by read_at descending
        response = await async_api_client.get(
            "/api/v1/reading-progress/my/",
            params={"sort_by": "read_at", "sort_order": "desc"},
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert len(data["items"]) == 2
        
        # Check that progress2 (newer read_at) comes first
        assert data["items"][0]["book_id"] == book2.id
        assert data["items"][1]["book_id"] == book1.id
        
        # Test default sorting (should be by created_at desc)
        response = await async_api_client.get(
            "/api/v1/reading-progress/my/",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert len(data["items"]) == 2
