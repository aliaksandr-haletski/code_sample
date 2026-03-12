import pytest
from datetime import datetime
from fastapi.testclient import TestClient
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from server.main import app
from server.book.models.book import ReadingProgress, Book
from server.user.models.user import User, UserTypeEnum
from tests.conftest import create_test_user_with_token, generate_unique_email, generate_unique_phone, async_session


@pytest.mark.asyncio
async def test_create_duplicate_reading_progress_should_fail(async_api_client: AsyncClient):
    """Test that creating duplicate reading progress for the same book should fail"""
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
        
        # Create first reading progress
        progress_data1 = {
            "book_id": book.id,
            "is_completed": False,
            "notes": "First progress"
        }
        
        response1 = await async_api_client.post(
            "/api/v1/reading-progress/",
            json=progress_data1,
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response1.status_code == 200
        data1 = response1.json()
        assert data1["book_id"] == book.id
        assert data1["is_completed"] == False
        
        # Try to create second reading progress for the same book
        progress_data2 = {
            "book_id": book.id,
            "is_completed": True,
            "notes": "Second progress"
        }
        
        response2 = await async_api_client.post(
            "/api/v1/reading-progress/",
            json=progress_data2,
            headers={"Authorization": f"Bearer {token}"}
        )
        
        # Should fail with 400 error
        assert response2.status_code == 400
        data2 = response2.json()
        assert "already exists" in data2["detail"]
        assert str(book.id) in data2["detail"]


@pytest.mark.asyncio
async def test_create_reading_progress_different_books_should_succeed(async_api_client: AsyncClient):
    """Test that creating reading progress for different books should succeed"""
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
        
        # Create reading progress for first book
        progress_data1 = {
            "book_id": book1.id,
            "is_completed": False,
            "notes": "First book progress"
        }
        
        response1 = await async_api_client.post(
            "/api/v1/reading-progress/",
            json=progress_data1,
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response1.status_code == 200
        data1 = response1.json()
        assert data1["book_id"] == book1.id
        
        # Create reading progress for second book
        progress_data2 = {
            "book_id": book2.id,
            "is_completed": True,
            "notes": "Second book progress"
        }
        
        response2 = await async_api_client.post(
            "/api/v1/reading-progress/",
            json=progress_data2,
            headers={"Authorization": f"Bearer {token}"}
        )
        
        # Should succeed
        assert response2.status_code == 200
        data2 = response2.json()
        assert data2["book_id"] == book2.id


@pytest.mark.asyncio
async def test_get_my_reading_progress_no_duplicates(async_api_client: AsyncClient):
    """Test that get_my_reading_progress returns no duplicates"""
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
            "is_completed": False,
            "notes": "Test progress"
        }
        
        response = await async_api_client.post(
            "/api/v1/reading-progress/",
            json=progress_data,
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200
        
        # Get reading progress
        response = await async_api_client.get(
            "/api/v1/reading-progress/my/",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert data["total"] == 1
        assert len(data["items"]) == 1
        assert data["items"][0]["book_id"] == book.id
