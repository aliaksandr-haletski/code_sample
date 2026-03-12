import pytest
import io
from httpx import AsyncClient
from server.core.postgres.setup_db import async_session
from server.user.mixins.user import UserCRUD
from server.book.enums.book_enums import HomeworkStatusEnum
from server.user.enums.user_enums import UserTypeEnum
from tests.conftest import (
    async_session, 
    generate_unique_email, 
    generate_unique_phone, 
    create_test_user_with_token
)


@pytest.mark.asyncio
async def test_message_files_by_message_ids(async_api_client: AsyncClient, test_user_pair):
    """Test getting message files by multiple message IDs"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    
    # Create homework
    mentor_headers = mentor_data["headers"]
    homework_data = {
        "title": "Test Homework",
        "description": "Test description",
        "status": HomeworkStatusEnum.assigned.value,
        "student_id": student_data["user"].id
    }
    
    create_response = await async_api_client.post(
        "/api/v1/homework/",
        headers=mentor_headers,
        json=homework_data
    )
    
    assert create_response.status_code == 200
    homework = create_response.json()
    
    # Create first message
    message_data_1 = {
        "content": "First message with files",
        "homework_id": homework["id"],
        "to_user_id": student_data["user"].id
    }
    
    message_response_1 = await async_api_client.post(
        "/api/v1/messages/",
        headers=mentor_headers,
        json=message_data_1
    )
    
    assert message_response_1.status_code == 200
    message_1 = message_response_1.json()
    message_1_id = message_1["id"]
    
    # Create second message
    message_data_2 = {
        "content": "Second message with files",
        "homework_id": homework["id"],
        "to_user_id": student_data["user"].id
    }
    
    message_response_2 = await async_api_client.post(
        "/api/v1/messages/",
        headers=mentor_headers,
        json=message_data_2
    )
    
    assert message_response_2.status_code == 200
    message_2 = message_response_2.json()
    message_2_id = message_2["id"]
    
    # Upload file to first message
    file_content_1 = b"Test file content 1"
    file_1 = io.BytesIO(file_content_1)
    
    upload_response_1 = await async_api_client.post(
        f"/api/v1/message-files/upload/{message_1_id}",
        headers=mentor_headers,
        files={"file": ("test1.txt", file_1, "text/plain")}
    )
    
    assert upload_response_1.status_code == 200
    file_1_data = upload_response_1.json()
    file_1_id = file_1_data["id"]
    
    # Upload file to second message
    file_content_2 = b"Test file content 2"
    file_2 = io.BytesIO(file_content_2)
    
    upload_response_2 = await async_api_client.post(
        f"/api/v1/message-files/upload/{message_2_id}",
        headers=mentor_headers,
        files={"file": ("test2.txt", file_2, "text/plain")}
    )
    
    assert upload_response_2.status_code == 200
    file_2_data = upload_response_2.json()
    file_2_id = file_2_data["id"]
    
    # Test getting files for both messages
    response = await async_api_client.get(
        f"/api/v1/message-files/messages/?ids={message_1_id},{message_2_id}",
        headers=mentor_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 2
    assert len(data["items"]) == 2
    
    # Check that both files are returned
    returned_ids = [item["id"] for item in data["items"]]
    assert file_1_id in returned_ids
    assert file_2_id in returned_ids
    
    # Test getting files for single message
    response = await async_api_client.get(
        f"/api/v1/message-files/messages/?ids={message_1_id}",
        headers=mentor_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert len(data["items"]) == 1
    assert data["items"][0]["id"] == file_1_id


@pytest.mark.asyncio
async def test_message_files_by_message_ids_invalid_format(async_api_client: AsyncClient, test_user_pair):
    """Test message files endpoint with invalid message IDs format"""
    mentor_data = test_user_pair["mentor"]
    
    # Test with invalid format
    response = await async_api_client.get(
        "/api/v1/message-files/messages/?ids=invalid,format",
        headers=mentor_data["headers"]
    )
    
    assert response.status_code == 400
    assert "Invalid IDs format" in response.json()["detail"]
    
    # Test with empty ids
    response = await async_api_client.get(
        "/api/v1/message-files/messages/?ids=",
        headers=mentor_data["headers"]
    )
    
    assert response.status_code == 400
    assert "At least one message ID must be provided" in response.json()["detail"]


@pytest.mark.asyncio
async def test_message_files_by_message_ids_access_control(async_api_client: AsyncClient, test_user_pair):
    """Test that users can only access message files from messages they have permission for"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    
    # Create a third user who has no access to the messages
    async with async_session() as session:
        third_user_email = generate_unique_email("third_user")
        third_user_phone = generate_unique_phone()
        third_user, third_user_token = await create_test_user_with_token(
            session, third_user_email, third_user_phone, UserTypeEnum.user, "Third", "User"
        )
        third_user_headers = {"Authorization": f"Bearer {third_user_token}"}
    
    # Create homework
    mentor_headers = mentor_data["headers"]
    homework_data = {
        "title": "Test Homework",
        "description": "Test description",
        "status": HomeworkStatusEnum.assigned.value,
        "student_id": student_data["user"].id
    }
    
    create_response = await async_api_client.post(
        "/api/v1/homework/",
        headers=mentor_headers,
        json=homework_data
    )
    
    assert create_response.status_code == 200
    homework = create_response.json()
    
    # Create message
    message_data = {
        "content": "Test message with files",
        "homework_id": homework["id"],
        "to_user_id": student_data["user"].id
    }
    
    message_response = await async_api_client.post(
        "/api/v1/messages/",
        headers=mentor_headers,
        json=message_data
    )
    
    assert message_response.status_code == 200
    message = message_response.json()
    message_id = message["id"]
    
    # Upload file
    file_content = b"Test file content"
    file = io.BytesIO(file_content)
    
    upload_response = await async_api_client.post(
        f"/api/v1/message-files/upload/{message_id}",
        headers=mentor_headers,
        files={"file": ("test.txt", file, "text/plain")}
    )
    
    assert upload_response.status_code == 200
    
    # Test that mentor can access the files
    response = await async_api_client.get(
        f"/api/v1/message-files/messages/?ids={message_id}",
        headers=mentor_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    
    # Test that student can access the files
    response = await async_api_client.get(
        f"/api/v1/message-files/messages/?ids={message_id}",
        headers=student_data["headers"]
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    
    # Test that third user cannot access the files
    response = await async_api_client.get(
        f"/api/v1/message-files/messages/?ids={message_id}",
        headers=third_user_headers
    )
    
    assert response.status_code == 404
    assert "No accessible messages found" in response.json()["detail"]


@pytest.mark.asyncio
async def test_message_files_by_message_ids_nonexistent_messages(async_api_client: AsyncClient, test_user_pair):
    """Test message files endpoint with non-existent message IDs"""
    mentor_data = test_user_pair["mentor"]
    
    # Test with non-existent message IDs
    response = await async_api_client.get(
        "/api/v1/message-files/messages/?ids=99999,99998",
        headers=mentor_data["headers"]
    )
    
    assert response.status_code == 404
    assert "No accessible messages found" in response.json()["detail"]


@pytest.mark.asyncio
async def test_message_files_by_message_ids_mixed_access(async_api_client: AsyncClient, test_user_pair):
    """Test message files endpoint with mix of accessible and non-accessible messages"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    
    # Create a third user who has no access to the messages
    async with async_session() as session:
        third_user_email = generate_unique_email("third_user")
        third_user_phone = generate_unique_phone()
        third_user, third_user_token = await create_test_user_with_token(
            session, third_user_email, third_user_phone, UserTypeEnum.user, "Third", "User"
        )
        third_user_headers = {"Authorization": f"Bearer {third_user_token}"}
    
    # Create homework
    mentor_headers = mentor_data["headers"]
    homework_data = {
        "title": "Test Homework",
        "description": "Test description",
        "status": HomeworkStatusEnum.assigned.value,
        "student_id": student_data["user"].id
    }
    
    create_response = await async_api_client.post(
        "/api/v1/homework/",
        headers=mentor_headers,
        json=homework_data
    )
    
    assert create_response.status_code == 200
    homework = create_response.json()
    
    # Create message
    message_data = {
        "content": "Test message with files",
        "homework_id": homework["id"],
        "to_user_id": student_data["user"].id
    }
    
    message_response = await async_api_client.post(
        "/api/v1/messages/",
        headers=mentor_headers,
        json=message_data
    )
    
    assert message_response.status_code == 200
    message = message_response.json()
    message_id = message["id"]
    
    # Upload file
    file_content = b"Test file content"
    file = io.BytesIO(file_content)
    
    upload_response = await async_api_client.post(
        f"/api/v1/message-files/upload/{message_id}",
        headers=mentor_headers,
        files={"file": ("test.txt", file, "text/plain")}
    )
    
    assert upload_response.status_code == 200
    
    # Test with mix of accessible and non-accessible message IDs
    response = await async_api_client.get(
        f"/api/v1/message-files/messages/?ids={message_id},99999,99998",
        headers=mentor_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1  # Only the accessible message's files
    
    # Test with third user (no access to any messages)
    response = await async_api_client.get(
        f"/api/v1/message-files/messages/?ids={message_id},99999,99998",
        headers=third_user_headers
    )
    
    assert response.status_code == 404
    assert "No accessible messages found" in response.json()["detail"]


@pytest.mark.asyncio
async def test_message_files_by_message_ids_empty_result(async_api_client: AsyncClient, test_user_pair):
    """Test message files endpoint when messages have no files"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    
    # Create homework
    mentor_headers = mentor_data["headers"]
    homework_data = {
        "title": "Test Homework",
        "description": "Test description",
        "status": HomeworkStatusEnum.assigned.value,
        "student_id": student_data["user"].id
    }
    
    create_response = await async_api_client.post(
        "/api/v1/homework/",
        headers=mentor_headers,
        json=homework_data
    )
    
    assert create_response.status_code == 200
    homework = create_response.json()
    
    # Create message without files
    message_data = {
        "content": "Message without files",
        "homework_id": homework["id"],
        "to_user_id": student_data["user"].id
    }
    
    message_response = await async_api_client.post(
        "/api/v1/messages/",
        headers=mentor_headers,
        json=message_data
    )
    
    assert message_response.status_code == 200
    message = message_response.json()
    message_id = message["id"]
    
    # Test getting files for message without files
    response = await async_api_client.get(
        f"/api/v1/message-files/messages/?ids={message_id}",
        headers=mentor_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 0
    assert len(data["items"]) == 0
