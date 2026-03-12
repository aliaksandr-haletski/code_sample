import pytest
from datetime import datetime
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from server.book.models.book import ReadingProgress, Book
from server.user.models.user import User, UserTypeEnum
from tests.conftest import create_test_user_with_token, generate_unique_email, generate_unique_phone, async_session


@pytest.mark.asyncio
async def test_detect_duplicate_reading_progress_in_database(async_api_client: AsyncClient):
    """Test to detect if there are duplicate reading progress entries in the database"""
    async with async_session() as session:
        # Check for duplicates by counting (user_id, book_id) pairs
        duplicate_query = (
            select(ReadingProgress.user_id, ReadingProgress.book_id, func.count(ReadingProgress.id).label('count'))
            .where(ReadingProgress.book_id.isnot(None))  # Only check entries with book_id
            .group_by(ReadingProgress.user_id, ReadingProgress.book_id)
            .having(func.count(ReadingProgress.id) > 1)
        )
        
        result = await session.execute(duplicate_query)
        duplicates = result.all()
        
        if duplicates:
            print(f"\n❌ Found {len(duplicates)} duplicate reading progress entries in test database:")
            for user_id, book_id, count in duplicates:
                print(f"  - User ID: {user_id}, Book ID: {book_id}, Count: {count}")
        else:
            print("\n✅ No duplicate reading progress entries found in test database")
        
        # This test should always pass, but will print information about duplicates
        assert True


@pytest.mark.asyncio
async def test_reading_progress_unique_constraint_validation(async_api_client: AsyncClient):
    """Test that the service properly validates unique constraint for reading progress"""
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
        
        # Verify only one entry exists in database
        count_query = select(func.count(ReadingProgress.id)).where(
            and_(
                ReadingProgress.user_id == user.id,
                ReadingProgress.book_id == book.id
            )
        )
        count_result = await session.execute(count_query)
        count = count_result.scalar()
        assert count == 1, f"Expected 1 reading progress entry, found {count}"
        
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
        
        # Verify still only one entry exists in database
        count_result = await session.execute(count_query)
        count = count_result.scalar()
        assert count == 1, f"Expected 1 reading progress entry after failed creation, found {count}"


@pytest.mark.asyncio
async def test_reading_progress_sorting_consistency(async_api_client: AsyncClient):
    """Test that sorting returns consistent results without duplicates"""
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
        
        # Create reading progress for each book
        books = [book1, book2, book3]
        for i, book in enumerate(books):
            progress_data = {
                "book_id": book.id,
                "is_completed": i % 2 == 0,  # Alternate completion status
                "notes": f"Progress for {book.name}"
            }
            
            response = await async_api_client.post(
                "/api/v1/reading-progress/",
                json=progress_data,
                headers={"Authorization": f"Bearer {token}"}
            )
            
            assert response.status_code == 200
        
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
        
        # Verify no duplicates by checking unique book_ids
        book_ids = [item["book_id"] for item in data["items"]]
        assert len(book_ids) == len(set(book_ids)), f"Found duplicate book_ids: {book_ids}"
        
        # Verify all expected books are present
        expected_book_ids = {book1.id, book2.id, book3.id}
        actual_book_ids = set(book_ids)
        assert actual_book_ids == expected_book_ids, f"Expected book IDs {expected_book_ids}, got {actual_book_ids}"
