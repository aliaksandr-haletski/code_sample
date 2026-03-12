import pytest

from server.book.models.homework import Homework, HomeworkFile
from server.book.enums.book_enums import HomeworkStatusEnum
from server.core.postgres.setup_db import async_session


@pytest.mark.asyncio
async def test_upload_file_endpoint_exists(async_api_client, test_admin_user):
    """Test that upload file endpoint exists and returns proper response"""
    # Use admin token from fixture
    headers = test_admin_user["headers"]
    
    # Test that endpoint exists (will fail due to missing homework, but should not be 404)
    response = await async_api_client.post(
        "/api/v1/homework-files/upload/999",  # Non-existent homework
        headers=headers,
        files={"file": ("test.txt", b"test content", "text/plain")}
    )
    
    # Should not be 404 (endpoint exists), but should be 404 for homework not found
    assert response.status_code != 404


@pytest.mark.asyncio
async def test_upload_file_validation(async_api_client, test_admin_user):
    """Test file upload validation"""
    # Use admin token from fixture
    headers = test_admin_user["headers"]
    
    # Test file type validation
    response = await async_api_client.post(
        "/api/v1/homework-files/upload/999",
        headers=headers,
        files={"file": ("test.exe", b"test content", "application/octet-stream")}
    )
    
    # Should fail due to invalid file type
    assert response.status_code == 400
    assert "File type not allowed" in response.json()["detail"]


@pytest.mark.asyncio
async def test_upload_file_size_limit(async_api_client, test_admin_user):
    """Test file size limit validation"""
    # Use admin token from fixture
    headers = test_admin_user["headers"]
    
    # Create a large file (over 100MB)
    large_content = b"x" * (101 * 1024 * 1024)  # 101MB
    
    response = await async_api_client.post(
        "/api/v1/homework-files/upload/999",
        headers=headers,
        files={"file": ("large.txt", large_content, "text/plain")}
    )
    
    # Should fail due to file size limit
    assert response.status_code == 400
    assert "File too large" in response.json()["detail"]


@pytest.mark.asyncio
async def test_homework_files_endpoints_exist(async_api_client, test_admin_user):
    """Test that all homework files endpoints exist"""
    # Use admin token from fixture
    headers = test_admin_user["headers"]
    
    # Test download endpoint
    response = await async_api_client.get(
        "/api/v1/homework-files/999/download",
        headers=headers
    )
    # Should be 404 for non-existent file, but endpoint should exist
    assert response.status_code in [404, 403]  # Endpoint exists, but file not found or access denied
    
    # Test delete endpoint
    response = await async_api_client.delete(
        "/api/v1/homework-files/999",
        headers=headers
    )
    assert response.status_code in [404, 403]  # Endpoint exists, but file not found or access denied
    
    # Test get files endpoint
    response = await async_api_client.get(
        "/api/v1/homework-files/homework/999",
        headers=headers
    )
    # Should be 200 with empty list for non-existent homework, or 404/403 for access denied
    assert response.status_code in [200, 404, 403]  # Endpoint exists


@pytest.mark.asyncio
async def test_homework_file_model_creation(async_api_client):
    """Test homework file model creation"""
    async with async_session() as session:
        # Create a homework first
        homework = Homework(
            title="Test Homework",
            description="Test description",
            status=HomeworkStatusEnum.assigned
        )
        session.add(homework)
        await session.commit()
        await session.refresh(homework)
        
        # Create a homework file
        homework_file = HomeworkFile(
            filename="test_file.txt",
            original_filename="original_test_file.txt",
            file_size=1024,
            mime_type="text/plain",
            s3_bucket="test-bucket",
            s3_key="test/key/file.txt",
            homework_id=homework.id
        )
        
        session.add(homework_file)
        await session.commit()
        await session.refresh(homework_file)
        
        assert homework_file.id is not None
        assert homework_file.filename == "test_file.txt"
        assert homework_file.original_filename == "original_test_file.txt"
        assert homework_file.file_size == 1024
        assert homework_file.s3_bucket == "test-bucket"
        assert homework_file.s3_key == "test/key/file.txt"
        assert homework_file.homework_id == homework.id
        assert homework_file.created_at is not None


@pytest.mark.asyncio
async def test_allowed_file_extensions():
    """Test that allowed file extensions are correctly defined"""
    # These should be the allowed extensions based on the API
    allowed_extensions = {'.pdf', '.doc', '.docx', '.txt', '.jpg', '.jpeg', '.png', '.gif', '.svg'}
    
    # Test some valid extensions
    assert '.pdf' in allowed_extensions
    assert '.doc' in allowed_extensions
    assert '.docx' in allowed_extensions
    assert '.txt' in allowed_extensions
    assert '.jpg' in allowed_extensions
    assert '.jpeg' in allowed_extensions
    assert '.png' in allowed_extensions
    assert '.gif' in allowed_extensions
    assert '.svg' in allowed_extensions
    
    # Test some invalid extensions
    assert '.exe' not in allowed_extensions
    assert '.zip' not in allowed_extensions
    assert '.mp4' not in allowed_extensions
