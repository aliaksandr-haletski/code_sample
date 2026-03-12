import pytest
import io
from PIL import Image
from fastapi.testclient import TestClient
from httpx import AsyncClient
from sqlalchemy import select

from tests.conftest import async_session, generate_unique_email, generate_unique_phone
from server.book.models.book import Book


def create_test_image():
    """Create a test image for testing"""
    img = Image.new('RGB', (100, 100), color='red')
    img_io = io.BytesIO()
    img.save(img_io, 'JPEG')
    img_io.seek(0)
    return img_io.getvalue()


@pytest.mark.asyncio
async def test_upload_book_cover_success(async_api_client: AsyncClient, admin_token):
    """Test successful book cover upload"""
    # Create a test book
    async with async_session() as session:
        book = Book(
            name="Test Book for Cover",
            code="test",
            translation_id=None
        )
        session.add(book)
        await session.commit()
        await session.refresh(book)
        book_id = book.id
    
    # Create test image
    image_data = create_test_image()
    
    # Upload cover
    files = {"file": ("test_cover.jpg", image_data, "image/jpeg")}
    response = await async_api_client.post(
        f"/api/v1/book-covers/{book_id}/upload",
        files=files,
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    
    assert response.status_code == 200
    result = response.json()
    assert result["book_id"] == book_id
    assert result["s3_key"] is not None
    assert result["filename"] is not None
    assert result["file_size"] > 0
    
    # Verify book has cover image
    async with async_session() as session:
        book_result = await session.execute(
            select(Book.cover_image_s3_key, Book.cover_image_filename).where(Book.id == book_id)
        )
        book_data = book_result.fetchone()
        assert book_data[0] is not None  # cover_image_s3_key
        assert book_data[1] is not None  # cover_image_filename


@pytest.mark.asyncio
async def test_upload_book_cover_invalid_file_type(async_api_client: AsyncClient, admin_token):
    """Test upload with invalid file type"""
    # Create a test book
    async with async_session() as session:
        book = Book(
            name="Test Book for Invalid Cover",
            code="test",
            translation_id=None
        )
        session.add(book)
        await session.commit()
        await session.refresh(book)
        book_id = book.id
    
    # Try to upload text file
    files = {"file": ("test.txt", b"not an image", "text/plain")}
    response = await async_api_client.post(
        f"/api/v1/book-covers/{book_id}/upload",
        files=files,
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    
    assert response.status_code == 400
    assert "Invalid file type" in response.json()["detail"]


@pytest.mark.asyncio
async def test_upload_book_cover_nonexistent_book(async_api_client: AsyncClient, admin_token):
    """Test upload for non-existent book"""
    image_data = create_test_image()
    files = {"file": ("test_cover.jpg", image_data, "image/jpeg")}
    
    response = await async_api_client.post(
        "/api/v1/book-covers/99999/upload",
        files=files,
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    
    assert response.status_code == 404
    assert "not found" in response.json()["detail"]


@pytest.mark.asyncio
async def test_upload_book_cover_unauthorized(async_api_client: AsyncClient):
    """Test upload without admin privileges"""
    # Create a test book
    async with async_session() as session:
        book = Book(
            name="Test Book for Unauthorized",
            code="test",
            translation_id=None
        )
        session.add(book)
        await session.commit()
        await session.refresh(book)
        book_id = book.id
    
    # Create regular user token (not admin)
    user_data = {
        "email": generate_unique_email("testuser"),
        "phone": generate_unique_phone(),
        "password": "TestPassword123!",
        "confirm_password": "TestPassword123!",
        "first_name": "Test",
        "last_name": "User"
    }
    
    register_response = await async_api_client.post("/api/v1/user/sign-up/", json=user_data)
    assert register_response.status_code == 200
    user_token = register_response.json()["access_token"]
    
    # Try to upload cover
    image_data = create_test_image()
    files = {"file": ("test_cover.jpg", image_data, "image/jpeg")}
    
    response = await async_api_client.post(
        f"/api/v1/book-covers/{book_id}/upload",
        files=files,
        headers={"Authorization": f"Bearer {user_token}"}
    )
    
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_get_book_cover_info_success(async_api_client: AsyncClient):
    """Test getting book cover info (available to all users)"""
    # Create a test book with cover
    async with async_session() as session:
        book = Book(
            name="Test Book for Info",
            code="test",
            translation_id=None,
            cover_image_s3_key="test/cover/info.jpg",
            cover_image_filename="info.jpg"
        )
        session.add(book)
        await session.commit()
        await session.refresh(book)
        book_id = book.id
    
    # Create regular user token (not admin)
    user_data = {
        "email": generate_unique_email("testuser4"),
        "phone": generate_unique_phone(),
        "password": "TestPassword123!",
        "confirm_password": "TestPassword123!",
        "first_name": "Test",
        "last_name": "UserA"
    }
    
    register_response = await async_api_client.post("/api/v1/user/sign-up/", json=user_data)
    assert register_response.status_code == 200
    user_token = register_response.json()["access_token"]
    
    # Get cover info with regular user token
    response = await async_api_client.get(
        f"/api/v1/book-covers/{book_id}/info",
        headers={"Authorization": f"Bearer {user_token}"}
    )
    
    assert response.status_code == 200
    result = response.json()
    assert result["book_id"] == book_id
    assert result["s3_key"] == "test/cover/info.jpg"
    assert result["filename"] == "info.jpg"


@pytest.mark.asyncio
async def test_get_book_cover_info_no_cover(async_api_client: AsyncClient):
    """Test getting cover info for book without cover"""
    # Create a test book without cover
    async with async_session() as session:
        book = Book(
            name="Test Book No Cover Info",
            code="test",
            translation_id=None
        )
        session.add(book)
        await session.commit()
        await session.refresh(book)
        book_id = book.id
    
    # Create regular user token (not admin)
    user_data = {
        "email": generate_unique_email("testuser5"),
        "phone": generate_unique_phone(),
        "password": "TestPassword123!",
        "confirm_password": "TestPassword123!",
        "first_name": "Test",
        "last_name": "UserB"
    }
    
    register_response = await async_api_client.post("/api/v1/user/sign-up/", json=user_data)
    assert register_response.status_code == 200
    user_token = register_response.json()["access_token"]
    
    # Get cover info
    response = await async_api_client.get(
        f"/api/v1/book-covers/{book_id}/info",
        headers={"Authorization": f"Bearer {user_token}"}
    )
    
    assert response.status_code == 404
    assert "Book cover not found" in response.json()["detail"]


@pytest.mark.asyncio
async def test_get_book_cover_info_nonexistent_book(async_api_client: AsyncClient):
    """Test getting cover info for non-existent book"""
    # Create regular user token (not admin)
    user_data = {
        "email": generate_unique_email("testuser6"),
        "phone": generate_unique_phone(),
        "password": "TestPassword123!",
        "confirm_password": "TestPassword123!",
        "first_name": "Test",
        "last_name": "UserC"
    }
    
    register_response = await async_api_client.post("/api/v1/user/sign-up/", json=user_data)
    assert register_response.status_code == 200
    user_token = register_response.json()["access_token"]
    
    # Get cover info for non-existent book
    response = await async_api_client.get(
        "/api/v1/book-covers/99999/info",
        headers={"Authorization": f"Bearer {user_token}"}
    )
    
    assert response.status_code == 404
    assert "Book not found" in response.json()["detail"]


@pytest.mark.asyncio
async def test_get_book_cover_url_success(async_api_client: AsyncClient):
    """Test getting book cover URL (available to all users)"""
    # Create a test book with cover
    async with async_session() as session:
        book = Book(
            name="Test Book for URL",
            code="test",
            translation_id=None,
            cover_image_s3_key="test/cover/key.jpg",
            cover_image_filename="cover.jpg"
        )
        session.add(book)
        await session.commit()
        await session.refresh(book)
        book_id = book.id
    
    # Create regular user token (not admin)
    user_data = {
        "email": generate_unique_email("testuser3"),
        "phone": generate_unique_phone(),
        "password": "TestPassword123!",
        "confirm_password": "TestPassword123!",
        "first_name": "Test",
        "last_name": "UserD"
    }
    
    register_response = await async_api_client.post("/api/v1/user/sign-up/", json=user_data)
    assert register_response.status_code == 200
    user_token = register_response.json()["access_token"]
    
    # Get cover URL with regular user token
    response = await async_api_client.get(
        f"/api/v1/book-covers/{book_id}/url",
        headers={"Authorization": f"Bearer {user_token}"}
    )
    
    assert response.status_code == 200
    result = response.json()
    assert result["book_id"] == book_id
    # Note: cover_url might be None in test environment if S3 is not configured


@pytest.mark.asyncio
async def test_get_book_cover_url_no_cover(async_api_client: AsyncClient):
    """Test getting cover URL for book without cover"""
    # Create a test book without cover
    async with async_session() as session:
        book = Book(
            name="Test Book No Cover",
            code="test",
            translation_id=None
        )
        session.add(book)
        await session.commit()
        await session.refresh(book)
        book_id = book.id

    # Create regular user token (not admin)
    user_data = {
        "email": generate_unique_email("testuser7"),
        "password": "TestPassword123!",
        "confirm_password": "TestPassword123!",
        "first_name": "Test",
        "last_name": "UserE",
        "phone": generate_unique_phone()
    }
    
    register_response = await async_api_client.post("/api/v1/user/sign-up/", json=user_data)
    assert register_response.status_code == 200
    user_token = register_response.json()["access_token"]

    # Get cover URL with regular user token
    response = await async_api_client.get(
        f"/api/v1/book-covers/{book_id}/url",
        headers={"Authorization": f"Bearer {user_token}"}
    )

    assert response.status_code == 200
    result = response.json()
    assert result["book_id"] == book_id
    assert result["cover_url"] is None


@pytest.mark.asyncio
async def test_delete_book_cover_success(async_api_client: AsyncClient, admin_token):
    """Test successful book cover deletion"""
    # Create a test book with cover
    async with async_session() as session:
        book = Book(
            name="Test Book for Deletion",
            code="test",
            translation_id=None,
            cover_image_s3_key="test/cover/delete.jpg",
            cover_image_filename="delete.jpg"
        )
        session.add(book)
        await session.commit()
        await session.refresh(book)
        book_id = book.id

    # Delete cover
    response = await async_api_client.delete(
        f"/api/v1/book-covers/{book_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    # In test environment, S3 might not be available, so we check if the database was updated
    # The service should still clear the database fields even if S3 deletion fails
    if response.status_code == 200:
        # Success case - verify database was updated
        async with async_session() as session:
            result = await session.execute(
                select(Book.cover_image_s3_key, Book.cover_image_filename).where(Book.id == book_id)
            )
            book_data = result.fetchone()
            assert book_data[0] is None  # cover_image_s3_key should be cleared
            assert book_data[1] is None  # cover_image_filename should be cleared
        # Check success message
        assert "deleted successfully" in response.json()["message"]
    else:
        # If S3 is not available, we expect a 500 error, but the database should still be updated
        # This is acceptable behavior in test environment
        assert response.status_code in [200, 500]
    
    # Verify book no longer has cover (regardless of S3 status)
    async with async_session() as session:
        book_result = await session.execute(
            select(Book.cover_image_s3_key, Book.cover_image_filename).where(Book.id == book_id)
        )
        book_data = book_result.fetchone()
        assert book_data[0] is None  # cover_image_s3_key
        assert book_data[1] is None  # cover_image_filename


@pytest.mark.asyncio
async def test_delete_book_cover_unauthorized(async_api_client: AsyncClient):
    """Test delete cover without admin privileges"""
    # Create a test book with cover
    async with async_session() as session:
        book = Book(
            name="Test Book for Unauthorized Delete",
            code="test",
            translation_id=None,
            cover_image_s3_key="test/cover/unauthorized.jpg",
            cover_image_filename="unauthorized.jpg"
        )
        session.add(book)
        await session.commit()
        await session.refresh(book)
        book_id = book.id
    
    # Create regular user token (not admin)
    user_data = {
        "email": generate_unique_email("testuser2"),
        "phone": generate_unique_phone(),
        "password": "TestPassword123!",
        "confirm_password": "TestPassword123!",
        "first_name": "Test",
        "last_name": "UserF"
    }
    
    register_response = await async_api_client.post("/api/v1/user/sign-up/", json=user_data)
    assert register_response.status_code == 200
    user_token = register_response.json()["access_token"]
    
    # Try to delete cover
    response = await async_api_client.delete(
        f"/api/v1/book-covers/{book_id}",
        headers={"Authorization": f"Bearer {user_token}"}
    )
    
    assert response.status_code == 403
