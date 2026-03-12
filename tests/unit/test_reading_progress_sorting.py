import pytest
from datetime import datetime, timedelta
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from server.book.models.book import ReadingProgress, Book
from server.user.models.user import User, UserTypeEnum
from tests.conftest import create_test_user_with_token, generate_unique_email, generate_unique_phone, async_session


@pytest.mark.asyncio
async def test_reading_progress_sort_by_read_at_asc_no_duplicates(async_api_client: AsyncClient):
    """Test that sorting by read_at asc returns no duplicates"""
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
        book3 = Book(name="Test Book 3", name_native="Test Book 3 Native", code="lev")
        session.add_all([book1, book2, book3])
        await session.commit()
        await session.refresh(book1)
        await session.refresh(book2)
        await session.refresh(book3)
        
        # Create reading progress entries with different read_at times
        now = datetime.now()
        progress1 = ReadingProgress(
            user_id=user.id,
            book_id=book1.id,
            is_completed=True,
            read_at=now - timedelta(days=2)  # Oldest
        )
        progress2 = ReadingProgress(
            user_id=user.id,
            book_id=book2.id,
            is_completed=True,
            read_at=now - timedelta(days=1)  # Middle
        )
        progress3 = ReadingProgress(
            user_id=user.id,
            book_id=book3.id,
            is_completed=True,
            read_at=now  # Newest
        )
        session.add_all([progress1, progress2, progress3])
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
        assert data["total"] == 3
        assert len(data["items"]) == 3
        
        # Check that books are sorted by read_at ascending
        assert data["items"][0]["book_id"] == book1.id  # Oldest
        assert data["items"][1]["book_id"] == book2.id  # Middle
        assert data["items"][2]["book_id"] == book3.id  # Newest
        
        # Verify no duplicates by checking unique book_ids
        book_ids = [item["book_id"] for item in data["items"]]
        assert len(book_ids) == len(set(book_ids)), "Found duplicate book_ids in response"


@pytest.mark.asyncio
async def test_reading_progress_sort_by_read_at_desc_no_duplicates(async_api_client: AsyncClient):
    """Test that sorting by read_at desc returns no duplicates"""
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
        book3 = Book(name="Test Book 3", name_native="Test Book 3 Native", code="lev")
        session.add_all([book1, book2, book3])
        await session.commit()
        await session.refresh(book1)
        await session.refresh(book2)
        await session.refresh(book3)
        
        # Create reading progress entries with different read_at times
        now = datetime.now()
        progress1 = ReadingProgress(
            user_id=user.id,
            book_id=book1.id,
            is_completed=True,
            read_at=now - timedelta(days=2)  # Oldest
        )
        progress2 = ReadingProgress(
            user_id=user.id,
            book_id=book2.id,
            is_completed=True,
            read_at=now - timedelta(days=1)  # Middle
        )
        progress3 = ReadingProgress(
            user_id=user.id,
            book_id=book3.id,
            is_completed=True,
            read_at=now  # Newest
        )
        session.add_all([progress1, progress2, progress3])
        await session.commit()
        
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
        assert data["total"] == 3
        assert len(data["items"]) == 3
        
        # Check that books are sorted by read_at descending
        assert data["items"][0]["book_id"] == book3.id  # Newest
        assert data["items"][1]["book_id"] == book2.id  # Middle
        assert data["items"][2]["book_id"] == book1.id  # Oldest
        
        # Verify no duplicates by checking unique book_ids
        book_ids = [item["book_id"] for item in data["items"]]
        assert len(book_ids) == len(set(book_ids)), "Found duplicate book_ids in response"


@pytest.mark.asyncio
async def test_reading_progress_default_sort_no_duplicates(async_api_client: AsyncClient):
    """Test that default sorting returns no duplicates"""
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
        book3 = Book(name="Test Book 3", name_native="Test Book 3 Native", code="lev")
        session.add_all([book1, book2, book3])
        await session.commit()
        await session.refresh(book1)
        await session.refresh(book2)
        await session.refresh(book3)
        
        # Create reading progress entries
        progress1 = ReadingProgress(
            user_id=user.id,
            book_id=book1.id,
            is_completed=True,
            read_at=datetime.now()
        )
        progress2 = ReadingProgress(
            user_id=user.id,
            book_id=book2.id,
            is_completed=True,
            read_at=datetime.now()
        )
        progress3 = ReadingProgress(
            user_id=user.id,
            book_id=book3.id,
            is_completed=True,
            read_at=datetime.now()
        )
        session.add_all([progress1, progress2, progress3])
        await session.commit()
        
        # Test default sorting (by created_at desc)
        response = await async_api_client.get(
            "/api/v1/reading-progress/my/",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert data["total"] == 3
        assert len(data["items"]) == 3
        
        # Verify no duplicates by checking unique book_ids
        book_ids = [item["book_id"] for item in data["items"]]
        assert len(book_ids) == len(set(book_ids)), "Found duplicate book_ids in response"
