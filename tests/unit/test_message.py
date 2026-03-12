import pytest
import jwt
from httpx import AsyncClient
from server.user.services.jwt_auth_service import SettingsJWT
from server.core.postgres.setup_db import async_session
from server.user.mixins.user import UserCRUD
from server.user.models.user import StudentMentor
from server.book.enums.book_enums import HomeworkStatusEnum
from server.user.enums.user_enums import UserTypeEnum
from tests.conftest import (
    async_session, 
    generate_unique_email, 
    generate_unique_phone, 
    create_test_user_with_token
)
from sqlalchemy import select


async def get_mentor_id_from_token(token: str) -> int:
    """Extract mentor_id from student token"""
    
    jwt_settings = SettingsJWT()
    token_data = jwt.decode(token, jwt_settings.JWT_SECRET_KEY, algorithms=[jwt_settings.JWT_ALGORITHM])
    student_id = token_data["user_id"]
    
    async with async_session() as session:
        # First try to get mentor from active StudentMentor relationship
        result = await session.execute(
            select(StudentMentor)
            .where(StudentMentor.student_id == student_id)
            .where(StudentMentor.is_active == True)
        )
        relationship = result.scalar_one_or_none()
        
        if relationship:
            return relationship.mentor_id
        
        # Fallback: try to get mentor_id from user (for backward compatibility during transition)
        student = await UserCRUD.get_first_by_filter({"id": student_id}, session)
        return getattr(student, 'mentor_id', None)


@pytest.mark.asyncio
async def test_message_create(async_api_client: AsyncClient, student_with_mentor, admin_token, test_books):
    """Test creating a message"""
    # Create a question first
    book_id = test_books[0]["id"]
    
    # Create chapter
    chapter_response = await async_api_client.post(
        "/api/v1/chapters/",
        json={
            "name": "Test Chapter",
            "order": 1,
            "book_id": book_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert chapter_response.status_code == 200
    chapter_id = chapter_response.json()["id"]
    
    # Create verse
    verse_response = await async_api_client.post(
        "/api/v1/verses/",
        json={
            "name": "Test Verse",
            "order": 1,
            "number": 1,
            "text": "Test verse text",
            "book_id": book_id,
            "chapter_id": chapter_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert verse_response.status_code == 200
    verse_id = verse_response.json()["id"]
    
    # Get mentor_id for the question
    mentor_id = await get_mentor_id_from_token(student_with_mentor)
    
    # Create question
    question_response = await async_api_client.post(
        "/api/v1/questions/",
        json={
            "title": "Test Question",
            "verse_id": verse_id,
            "mentor_id": mentor_id
        },
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert question_response.status_code == 200
    question_id = question_response.json()["id"]
    
    # Create message
    message_data = {
        "content": "Test message content",
        "question_id": question_id,
        "to_user_id": 1  # Assuming user ID 1 exists
    }
    
    message_response = await async_api_client.post(
        "/api/v1/messages/",
        json=message_data,
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert message_response.status_code == 200
    message = message_response.json()
    assert message["content"] == "Test message content"
    assert message["question_id"] == question_id
    assert message["to_user_id"] == 1
    assert message["is_read"] is False


@pytest.mark.asyncio
async def test_messages_read(async_api_client: AsyncClient, student_with_mentor, admin_token, test_books):
    """Test reading messages"""
    # Create a message first
    book_id = test_books[0]["id"]
    
    # Create chapter and verse
    chapter_response = await async_api_client.post(
        "/api/v1/chapters/",
        json={
            "name": "Test Chapter",
            "order": 1,
            "book_id": book_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    chapter_id = chapter_response.json()["id"]
    
    verse_response = await async_api_client.post(
        "/api/v1/verses/",
        json={
            "name": "Test Verse",
            "order": 1,
            "number": 1,
            "text": "Test verse text",
            "book_id": book_id,
            "chapter_id": chapter_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    verse_id = verse_response.json()["id"]
    
    # Get mentor_id for the question
    mentor_id = await get_mentor_id_from_token(student_with_mentor)
    
    # Create question
    question_response = await async_api_client.post(
        "/api/v1/questions/",
        json={
            "title": "Test Question",
            "verse_id": verse_id,
            "mentor_id": mentor_id
        },
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    question_id = question_response.json()["id"]
    
    # Create message
    message_response = await async_api_client.post(
        "/api/v1/messages/",
        json={
            "content": "Test message for read",
            "question_id": question_id,
            "to_user_id": 1
        },
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert message_response.status_code == 200
    
    # Read messages
    messages_response = await async_api_client.get(
        f"/api/v1/messages/?question_id={question_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert messages_response.status_code == 200
    messages_data = messages_response.json()
    assert "items" in messages_data
    assert "total" in messages_data
    assert "page" in messages_data
    assert "size" in messages_data
    assert "pages" in messages_data
    messages = messages_data["items"]
    assert len(messages) >= 1


@pytest.mark.asyncio
async def test_message_update(async_api_client: AsyncClient, student_with_mentor, admin_token, test_books):
    """Test updating a message"""
    # Create a message first
    book_id = test_books[0]["id"]
    
    # Create chapter and verse
    chapter_response = await async_api_client.post(
        "/api/v1/chapters/",
        json={
            "name": "Test Chapter",
            "order": 1,
            "book_id": book_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    chapter_id = chapter_response.json()["id"]
    
    verse_response = await async_api_client.post(
        "/api/v1/verses/",
        json={
            "name": "Test Verse",
            "order": 1,
            "number": 1,
            "text": "Test verse text",
            "book_id": book_id,
            "chapter_id": chapter_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    verse_id = verse_response.json()["id"]
    
    # Get mentor_id for the question
    mentor_id = await get_mentor_id_from_token(student_with_mentor)
    
    # Create question
    question_response = await async_api_client.post(
        "/api/v1/questions/",
        json={
            "title": "Test Question",
            "verse_id": verse_id,
            "mentor_id": mentor_id
        },
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    question_id = question_response.json()["id"]
    
    # Create message
    message_response = await async_api_client.post(
        "/api/v1/messages/",
        json={
            "content": "Original content",
            "question_id": question_id,
            "to_user_id": 1
        },
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert message_response.status_code == 200
    message_id = message_response.json()["id"]
    
    # Update message
    update_data = {
        "content": "Updated content",
        "is_read": True
    }
    
    update_response = await async_api_client.put(
        f"/api/v1/messages/{message_id}",
        json=update_data,
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert update_response.status_code == 200
    updated_message = update_response.json()
    assert updated_message["content"] == "Updated content"
    assert updated_message["is_read"] is True


@pytest.mark.asyncio
async def test_message_delete(async_api_client: AsyncClient, student_with_mentor, admin_token, test_books):
    """Test deleting a message"""
    # Create a message first
    book_id = test_books[0]["id"]
    
    # Create chapter and verse
    chapter_response = await async_api_client.post(
        "/api/v1/chapters/",
        json={
            "name": "Test Chapter",
            "order": 1,
            "book_id": book_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    chapter_id = chapter_response.json()["id"]
    
    verse_response = await async_api_client.post(
        "/api/v1/verses/",
        json={
            "name": "Test Verse",
            "order": 1,
            "number": 1,
            "text": "Test verse text",
            "book_id": book_id,
            "chapter_id": chapter_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    verse_id = verse_response.json()["id"]
    
    # Get mentor_id for the question
    mentor_id = await get_mentor_id_from_token(student_with_mentor)
    
    # Create question
    question_response = await async_api_client.post(
        "/api/v1/questions/",
        json={
            "title": "Test Question",
            "verse_id": verse_id,
            "mentor_id": mentor_id
        },
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    question_id = question_response.json()["id"]
    
    # Create message
    message_response = await async_api_client.post(
        "/api/v1/messages/",
        json={
            "content": "Message to delete",
            "question_id": question_id,
            "to_user_id": 1
        },
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert message_response.status_code == 200
    message_id = message_response.json()["id"]
    
    # Delete message
    delete_response = await async_api_client.delete(
        f"/api/v1/messages/{message_id}",
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert delete_response.status_code == 200
    
    # Verify message is deleted
    get_response = await async_api_client.get(
        f"/api/v1/messages/{message_id}",
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert get_response.status_code == 404


@pytest.mark.asyncio
async def test_message_from_user_auto_set(async_api_client: AsyncClient, student_with_mentor, admin_token, test_books):
    """Test that from_user_id is automatically set to current user"""
    # Create a message first
    book_id = test_books[0]["id"]
    
    # Create chapter and verse
    chapter_response = await async_api_client.post(
        "/api/v1/chapters/",
        json={
            "name": "Test Chapter",
            "order": 1,
            "book_id": book_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    chapter_id = chapter_response.json()["id"]
    
    verse_response = await async_api_client.post(
        "/api/v1/verses/",
        json={
            "name": "Test Verse",
            "order": 1,
            "number": 1,
            "text": "Test verse text",
            "book_id": book_id,
            "chapter_id": chapter_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    verse_id = verse_response.json()["id"]
    
    # Get mentor_id for the question
    mentor_id = await get_mentor_id_from_token(student_with_mentor)
    
    # Create question
    question_response = await async_api_client.post(
        "/api/v1/questions/",
        json={
            "title": "Test Question",
            "verse_id": verse_id,
            "mentor_id": mentor_id
        },
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    question_id = question_response.json()["id"]
    
    # Create message with from_user_id in request (should be ignored)
    message_data = {
        "content": "Test message",
        "question_id": question_id,
        "to_user_id": 1,
        "from_user_id": 999  # This should be ignored
    }
    
    message_response = await async_api_client.post(
        "/api/v1/messages/",
        json=message_data,
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert message_response.status_code == 200
    message = message_response.json()
    
    # Verify that from_user_id is set to current user, not the value from request
    assert message["from_user_id"] != 999
    # The actual user ID will depend on the test setup, but it should be set
    assert message["from_user_id"] is not None 


@pytest.mark.asyncio
async def test_create_message_with_homework_access_granted(async_api_client, test_user_pair):
    """Test creating message with homework_id when user has access"""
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
    
    # Create message as mentor (has access)
    message_data = {
        "content": "Test message from mentor",
        "homework_id": homework["id"],
        "to_user_id": student_data["user"].id
    }
    
    response = await async_api_client.post(
        "/api/v1/messages/",
        headers=mentor_headers,
        json=message_data
    )
    
    assert response.status_code == 200
    message = response.json()
    assert message["content"] == "Test message from mentor"
    assert message["homework_id"] == homework["id"]
    assert message["from_user_id"] == mentor_data["user"].id
    assert message["to_user_id"] == student_data["user"].id


@pytest.mark.asyncio
async def test_create_message_with_homework_access_granted_student(async_api_client, test_user_pair):
    """Test creating message with homework_id when student has access"""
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
    
    # Create message as student (has access)
    student_headers = student_data["headers"]
    message_data = {
        "content": "Test message from student",
        "homework_id": homework["id"],
        "to_user_id": mentor_data["user"].id
    }
    
    response = await async_api_client.post(
        "/api/v1/messages/",
        headers=student_headers,
        json=message_data
    )
    
    assert response.status_code == 200
    message = response.json()
    assert message["content"] == "Test message from student"
    assert message["homework_id"] == homework["id"]
    assert message["from_user_id"] == student_data["user"].id
    assert message["to_user_id"] == mentor_data["user"].id


@pytest.mark.asyncio
async def test_create_message_with_homework_access_denied(async_api_client, test_user_pair):
    """Test creating message with homework_id when user has no access"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    
    # Create a third user who has no access to the homework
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
    
    # Try to create message as third user (no access)
    message_data = {
        "content": "Test message from unauthorized user",
        "homework_id": homework["id"],
        "to_user_id": mentor_data["user"].id
    }
    
    response = await async_api_client.post(
        "/api/v1/messages/",
        headers=third_user_headers,
        json=message_data
    )
    
    assert response.status_code == 403
    assert "Access denied" in response.json()["detail"]
    assert "mentor or student" in response.json()["detail"]


@pytest.mark.asyncio
async def test_create_message_with_nonexistent_homework(async_api_client, test_user_pair):
    """Test creating message with non-existent homework_id"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    
    # Try to create message with non-existent homework_id
    message_data = {
        "content": "Test message",
        "homework_id": 99999,  # Non-existent ID
        "to_user_id": student_data["user"].id
    }
    
    response = await async_api_client.post(
        "/api/v1/messages/",
        headers=mentor_data["headers"],
        json=message_data
    )
    
    assert response.status_code == 400
    assert "Homework not found" in response.json()["detail"]


@pytest.mark.asyncio
async def test_create_message_with_both_question_and_homework(async_api_client, test_user_pair):
    """Test creating message with both question_id and homework_id (should fail)"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    
    # Try to create message with both question_id and homework_id
    message_data = {
        "content": "Test message",
        "question_id": 1,
        "homework_id": 1,
        "to_user_id": student_data["user"].id
    }
    
    response = await async_api_client.post(
        "/api/v1/messages/",
        headers=mentor_data["headers"],
        json=message_data
    )
    
    assert response.status_code == 400
    assert "cannot set both question_id and homework_id" in response.json()["detail"]


@pytest.mark.asyncio
async def test_create_message_without_question_or_homework(async_api_client, test_user_pair):
    """Test creating message without question_id or homework_id (should fail)"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    
    # Try to create message without question_id or homework_id
    message_data = {
        "content": "Test message",
        "to_user_id": student_data["user"].id
    }
    
    response = await async_api_client.post(
        "/api/v1/messages/",
        headers=mentor_data["headers"],
        json=message_data
    )
    
    assert response.status_code == 400
    assert "must set either question_id or homework_id" in response.json()["detail"]


@pytest.mark.asyncio
async def test_get_messages_with_homework_filter(async_api_client, test_user_pair):
    """Test getting messages filtered by homework_id"""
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
    
    # Create message in homework
    message_data = {
        "content": "Test message in homework",
        "homework_id": homework["id"],
        "to_user_id": student_data["user"].id
    }
    
    create_message_response = await async_api_client.post(
        "/api/v1/messages/",
        headers=mentor_headers,
        json=message_data
    )
    
    assert create_message_response.status_code == 200
    
    # Get messages filtered by homework_id
    response = await async_api_client.get(
        f"/api/v1/messages/?homework_id={homework['id']}",
        headers=mentor_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["content"] == "Test message in homework"


@pytest.mark.asyncio
async def test_bulk_mark_as_read_success(async_api_client, test_user_pair):
    """Test successful bulk mark as read"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    
    # Create homework
    mentor_headers = mentor_data["headers"]
    homework_data = {
        "title": "Test Homework for Bulk",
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
    
    # Create multiple messages from mentor to student
    message_ids = []
    for i in range(3):
        message_data = {
            "content": f"Test message {i+1}",
            "homework_id": homework["id"],
            "to_user_id": student_data["user"].id
        }
        
        create_message_response = await async_api_client.post(
            "/api/v1/messages/",
            headers=mentor_headers,
            json=message_data
        )
        
        assert create_message_response.status_code == 200
        message = create_message_response.json()
        message_ids.append(message["id"])
    
    # Verify messages are unread
    response = await async_api_client.get(
        f"/api/v1/messages/?homework_id={homework['id']}",
        headers=student_data["headers"]
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 3
    for message in data["items"]:
        assert message["is_read"] == False
    
    # Bulk mark as read using student credentials (recipient)
    bulk_request = {
        "ids": message_ids
    }
    
    bulk_response = await async_api_client.post(
        "/api/v1/messages/bulk-mark-as-read",
        headers=student_data["headers"],
        json=bulk_request
    )
    
    assert bulk_response.status_code == 200
    result = bulk_response.json()
    assert result["processed_count"] == 3
    assert result["updated_count"] == 3
    assert result["skipped_count"] == 0
    
    # Verify messages are now read
    response = await async_api_client.get(
        f"/api/v1/messages/?homework_id={homework['id']}",
        headers=student_data["headers"]
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 3
    for message in data["items"]:
        assert message["is_read"] == True


@pytest.mark.asyncio
async def test_bulk_mark_as_read_unauthorized_sender(async_api_client, test_user_pair):
    """Test that sender cannot mark their own messages as read"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    
    # Create homework
    mentor_headers = mentor_data["headers"]
    homework_data = {
        "title": "Test Homework for Unauthorized",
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
    
    # Create message from mentor to student
    message_data = {
        "content": "Test message from mentor",
        "homework_id": homework["id"],
        "to_user_id": student_data["user"].id
    }
    
    create_message_response = await async_api_client.post(
        "/api/v1/messages/",
        headers=mentor_headers,
        json=message_data
    )
    
    assert create_message_response.status_code == 200
    message = create_message_response.json()
    
    # Try to bulk mark as read using mentor credentials (sender) - should be skipped
    bulk_request = {
        "ids": [message["id"]]
    }
    
    bulk_response = await async_api_client.post(
        "/api/v1/messages/bulk-mark-as-read",
        headers=mentor_headers,
        json=bulk_request
    )
    
    assert bulk_response.status_code == 200
    result = bulk_response.json()
    assert result["processed_count"] == 1
    assert result["updated_count"] == 0  # Should not update sender's own messages
    assert result["skipped_count"] == 1
    
    # Verify message is still unread
    response = await async_api_client.get(
        f"/api/v1/messages/?homework_id={homework['id']}",
        headers=student_data["headers"]
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["is_read"] == False


@pytest.mark.asyncio
async def test_bulk_mark_as_read_mixed_scenarios(async_api_client, test_user_pair):
    """Test bulk mark as read with mixed scenarios (some valid, some invalid)"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    
    # Create homework
    mentor_headers = mentor_data["headers"]
    homework_data = {
        "title": "Test Homework for Mixed",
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
    
    # Create message from mentor to student
    message_data = {
        "content": "Test message to student",
        "homework_id": homework["id"],
        "to_user_id": student_data["user"].id
    }
    
    create_message_response = await async_api_client.post(
        "/api/v1/messages/",
        headers=mentor_headers,
        json=message_data
    )
    
    assert create_message_response.status_code == 200
    message_to_student = create_message_response.json()
    
    # Create message from student to mentor
    message_data_reverse = {
        "content": "Test message to mentor",
        "homework_id": homework["id"],
        "to_user_id": mentor_data["user"].id
    }
    
    create_message_response_reverse = await async_api_client.post(
        "/api/v1/messages/",
        headers=student_data["headers"],
        json=message_data_reverse
    )
    
    assert create_message_response_reverse.status_code == 200
    message_to_mentor = create_message_response_reverse.json()
    
    # Try to bulk mark both messages using student credentials
    # Should only mark the message sent TO student, skip the one sent BY student
    bulk_request = {
        "ids": [message_to_student["id"], message_to_mentor["id"]]
    }
    
    bulk_response = await async_api_client.post(
        "/api/v1/messages/bulk-mark-as-read",
        headers=student_data["headers"],
        json=bulk_request
    )
    
    assert bulk_response.status_code == 200
    result = bulk_response.json()
    assert result["processed_count"] == 2
    assert result["updated_count"] == 1  # Only message sent TO student
    assert result["skipped_count"] == 1  # Message sent BY student is skipped
    
    # Verify results
    response = await async_api_client.get(
        f"/api/v1/messages/?homework_id={homework['id']}",
        headers=student_data["headers"]
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 2
    
    # Find the messages and check their read status
    for message in data["items"]:
        if message["id"] == message_to_student["id"]:
            assert message["is_read"] == True  # Should be marked as read
        elif message["id"] == message_to_mentor["id"]:
            assert message["is_read"] == False  # Should remain unread (sent by student)


@pytest.mark.asyncio
async def test_bulk_mark_as_read_empty_ids(async_api_client, test_user_pair):
    """Test bulk mark as read with empty IDs list"""
    student_data = test_user_pair["student"]
    
    bulk_request = {
        "ids": []
    }
    
    bulk_response = await async_api_client.post(
        "/api/v1/messages/bulk-mark-as-read",
        headers=student_data["headers"],
        json=bulk_request
    )
    
    assert bulk_response.status_code == 400
    assert "No message IDs provided" in bulk_response.json()["detail"]


@pytest.mark.asyncio
async def test_bulk_mark_as_read_too_many_ids(async_api_client, test_user_pair):
    """Test bulk mark as read with too many IDs"""
    student_data = test_user_pair["student"]
    
    # Create list with 101 IDs (exceeds limit of 100)
    bulk_request = {
        "ids": list(range(1, 102))
    }
    
    bulk_response = await async_api_client.post(
        "/api/v1/messages/bulk-mark-as-read",
        headers=student_data["headers"],
        json=bulk_request
    )
    
    assert bulk_response.status_code == 400
    assert "Too many message IDs" in bulk_response.json()["detail"]


@pytest.mark.asyncio
async def test_bulk_mark_as_read_nonexistent_ids(async_api_client, test_user_pair):
    """Test bulk mark as read with non-existent message IDs"""
    student_data = test_user_pair["student"]
    
    bulk_request = {
        "ids": [99999, 99998]  # Non-existent IDs
    }
    
    bulk_response = await async_api_client.post(
        "/api/v1/messages/bulk-mark-as-read",
        headers=student_data["headers"],
        json=bulk_request
    )
    
    assert bulk_response.status_code == 200
    result = bulk_response.json()
    assert result["processed_count"] == 0  # No messages found
    assert result["updated_count"] == 0
    assert result["skipped_count"] == 0


@pytest.mark.asyncio
async def test_homework_unread_count_after_mentor_message(async_api_client, test_user_pair, test_books):
    """Test that homework unread_messages count increases when mentor sends message to student"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    
    # Create homework
    mentor_headers = mentor_data["headers"]
    book_id = test_books[0]["id"]
    homework_data = {
        "title": "Test Homework for Unread Count",
        "description": "Test description",
        "status": HomeworkStatusEnum.assigned.value,
        "student_id": student_data["user"].id,
        "book_id": book_id
    }
    
    create_response = await async_api_client.post(
        "/api/v1/homework/",
        headers=mentor_headers,
        json=homework_data
    )
    
    assert create_response.status_code == 200
    homework = create_response.json()
    
    # Check initial unread_messages count as student (should be 0)
    get_homework_response = await async_api_client.get(
        f"/api/v1/homework/{homework['id']}",
        headers=student_data["headers"]
    )
    
    assert get_homework_response.status_code == 200
    initial_homework = get_homework_response.json()
    assert initial_homework["unread_messages"] == 0, f"Expected 0 unread messages initially, got {initial_homework['unread_messages']}"
    
    # Create message from mentor to student
    message_data = {
        "content": "Test message from mentor to student",
        "homework_id": homework["id"],
        "to_user_id": student_data["user"].id
    }
    
    create_message_response = await async_api_client.post(
        "/api/v1/messages/",
        headers=mentor_headers,
        json=message_data
    )
    
    assert create_message_response.status_code == 200
    message = create_message_response.json()
    assert message["is_read"] == False  # Message should be unread initially
    
    # Check homework unread_messages count as student after message creation (should be 1)
    get_homework_response_after = await async_api_client.get(
        f"/api/v1/homework/{homework['id']}",
        headers=student_data["headers"]
    )
    
    assert get_homework_response_after.status_code == 200
    updated_homework = get_homework_response_after.json()
    assert updated_homework["unread_messages"] == 1, f"Expected 1 unread message after creation, got {updated_homework['unread_messages']}"
    
    # Verify that mentor sees 0 unread messages (since they sent the message)
    get_homework_response_mentor = await async_api_client.get(
        f"/api/v1/homework/{homework['id']}",
        headers=mentor_headers
    )
    
    assert get_homework_response_mentor.status_code == 200
    mentor_homework = get_homework_response_mentor.json()
    assert mentor_homework["unread_messages"] == 0, f"Expected 0 unread messages for mentor, got {mentor_homework['unread_messages']}"


@pytest.mark.asyncio
async def test_homework_unread_count_dynamic_calculation(async_api_client, test_user_pair, test_books):
    """Test that homework unread_messages count is calculated dynamically (not cached)"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    
    # Create homework
    mentor_headers = mentor_data["headers"]
    book_id = test_books[0]["id"]
    homework_data = {
        "title": "Test Homework for Dynamic Calculation",
        "description": "Test description",
        "status": HomeworkStatusEnum.assigned.value,
        "student_id": student_data["user"].id,
        "book_id": book_id
    }
    
    create_response = await async_api_client.post(
        "/api/v1/homework/",
        headers=mentor_headers,
        json=homework_data
    )
    
    assert create_response.status_code == 200
    homework = create_response.json()
    
    # Check initial unread_messages count as student (should be 0)
    get_homework_response = await async_api_client.get(
        f"/api/v1/homework/{homework['id']}",
        headers=student_data["headers"]
    )
    
    assert get_homework_response.status_code == 200
    initial_homework = get_homework_response.json()
    assert initial_homework["unread_messages"] == 0
    
    # Create first message from mentor to student
    message_data_1 = {
        "content": "First message from mentor",
        "homework_id": homework["id"],
        "to_user_id": student_data["user"].id
    }
    
    create_message_response_1 = await async_api_client.post(
        "/api/v1/messages/",
        headers=mentor_headers,
        json=message_data_1
    )
    
    assert create_message_response_1.status_code == 200
    
    # Check unread count after first message (should be 1)
    get_homework_response_1 = await async_api_client.get(
        f"/api/v1/homework/{homework['id']}",
        headers=student_data["headers"]
    )
    
    assert get_homework_response_1.status_code == 200
    homework_after_first = get_homework_response_1.json()
    assert homework_after_first["unread_messages"] == 1
    
    # Create second message from mentor to student
    message_data_2 = {
        "content": "Second message from mentor",
        "homework_id": homework["id"],
        "to_user_id": student_data["user"].id
    }
    
    create_message_response_2 = await async_api_client.post(
        "/api/v1/messages/",
        headers=mentor_headers,
        json=message_data_2
    )
    
    assert create_message_response_2.status_code == 200
    
    # Check unread count after second message (should be 2)
    get_homework_response_2 = await async_api_client.get(
        f"/api/v1/homework/{homework['id']}",
        headers=student_data["headers"]
    )
    
    assert get_homework_response_2.status_code == 200
    homework_after_second = get_homework_response_2.json()
    assert homework_after_second["unread_messages"] == 2
    
    # Mark one message as read
    message_1 = create_message_response_1.json()
    mark_read_response = await async_api_client.patch(
        f"/api/v1/messages/{message_1['id']}/mark_as_read",
        headers=student_data["headers"],
        json={"is_read": True}
    )
    
    assert mark_read_response.status_code == 200
    
    # Check unread count after marking one as read (should be 1)
    get_homework_response_3 = await async_api_client.get(
        f"/api/v1/homework/{homework['id']}",
        headers=student_data["headers"]
    )
    
    assert get_homework_response_3.status_code == 200
    homework_after_mark_read = get_homework_response_3.json()
    assert homework_after_mark_read["unread_messages"] == 1


@pytest.mark.asyncio
async def test_homework_unread_messages_count_after_message_creation(async_api_client, test_user_pair):
    """Test that homework unread_messages count increases when message is created from mentor to student"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    
    # Create homework
    mentor_headers = mentor_data["headers"]
    homework_data = {
        "title": "Test Homework for Unread Count",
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
    
    # Check initial unread_messages count (should be 0)
    get_homework_response = await async_api_client.get(
        f"/api/v1/homework/{homework['id']}",
        headers=student_data["headers"]
    )
    
    assert get_homework_response.status_code == 200
    initial_homework = get_homework_response.json()
    assert initial_homework["unread_messages"] == 0
    
    # Create message from mentor to student
    message_data = {
        "content": "Test message from mentor to student",
        "homework_id": homework["id"],
        "to_user_id": student_data["user"].id
    }
    
    create_message_response = await async_api_client.post(
        "/api/v1/messages/",
        headers=mentor_headers,
        json=message_data
    )
    
    assert create_message_response.status_code == 200
    message = create_message_response.json()
    assert message["is_read"] == False  # Message should be unread initially
    
    # Check homework unread_messages count after message creation (should be 1)
    get_homework_response_after = await async_api_client.get(
        f"/api/v1/homework/{homework['id']}",
        headers=student_data["headers"]
    )
    
    assert get_homework_response_after.status_code == 200
    updated_homework = get_homework_response_after.json()
    assert updated_homework["unread_messages"] == 1, f"Expected unread_messages to be 1, but got {updated_homework['unread_messages']}"
    
    # Verify that mentor sees 0 unread messages (since they sent the message)
    get_homework_response_mentor = await async_api_client.get(
        f"/api/v1/homework/{homework['id']}",
        headers=mentor_headers
    )
    
    assert get_homework_response_mentor.status_code == 200
    mentor_homework = get_homework_response_mentor.json()
    assert mentor_homework["unread_messages"] == 0  # Mentor should see 0 unread messages


@pytest.mark.asyncio
async def test_homework_unread_messages_count_after_message_mark_as_read(async_api_client, test_user_pair):
    """Test that homework unread_messages count decreases when message is marked as read"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    
    # Create homework
    mentor_headers = mentor_data["headers"]
    homework_data = {
        "title": "Test Homework for Mark as Read",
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
    
    # Create message from mentor to student
    message_data = {
        "content": "Test message to be marked as read",
        "homework_id": homework["id"],
        "to_user_id": student_data["user"].id
    }
    
    create_message_response = await async_api_client.post(
        "/api/v1/messages/",
        headers=mentor_headers,
        json=message_data
    )
    
    assert create_message_response.status_code == 200
    message = create_message_response.json()
    
    # Verify unread count is 1
    get_homework_response = await async_api_client.get(
        f"/api/v1/homework/{homework['id']}",
        headers=student_data["headers"]
    )
    
    assert get_homework_response.status_code == 200
    homework_with_unread = get_homework_response.json()
    assert homework_with_unread["unread_messages"] == 1
    
    # Mark message as read
    mark_read_response = await async_api_client.patch(
        f"/api/v1/messages/{message['id']}/mark_as_read",
        headers=student_data["headers"],
        json={"is_read": True}
    )
    
    assert mark_read_response.status_code == 200
    
    # Verify unread count is now 0
    get_homework_response_after = await async_api_client.get(
        f"/api/v1/homework/{homework['id']}",
        headers=student_data["headers"]
    )
    
    assert get_homework_response_after.status_code == 200
    homework_after_read = get_homework_response_after.json()
    assert homework_after_read["unread_messages"] == 0


@pytest.mark.asyncio
async def test_homework_unread_messages_count_multiple_messages(async_api_client, test_user_pair):
    """Test unread_messages count with multiple messages"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    
    # Create homework
    mentor_headers = mentor_data["headers"]
    homework_data = {
        "title": "Test Homework for Multiple Messages",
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
    
    # Create 3 messages from mentor to student
    message_ids = []
    for i in range(3):
        message_data = {
            "content": f"Test message {i+1}",
            "homework_id": homework["id"],
            "to_user_id": student_data["user"].id
        }
        
        create_message_response = await async_api_client.post(
            "/api/v1/messages/",
            headers=mentor_headers,
            json=message_data
        )
        
        assert create_message_response.status_code == 200
        message = create_message_response.json()
        message_ids.append(message["id"])
    
    # Verify unread count is 3
    get_homework_response = await async_api_client.get(
        f"/api/v1/homework/{homework['id']}",
        headers=student_data["headers"]
    )
    
    assert get_homework_response.status_code == 200
    homework_with_messages = get_homework_response.json()
    assert homework_with_messages["unread_messages"] == 3
    
    # Mark one message as read
    mark_read_response = await async_api_client.patch(
        f"/api/v1/messages/{message_ids[0]}/mark_as_read",
        headers=student_data["headers"],
        json={"is_read": True}
    )
    
    assert mark_read_response.status_code == 200
    
    # Verify unread count is now 2
    get_homework_response_after = await async_api_client.get(
        f"/api/v1/homework/{homework['id']}",
        headers=student_data["headers"]
    )
    
    assert get_homework_response_after.status_code == 200
    homework_after_partial_read = get_homework_response_after.json()
    assert homework_after_partial_read["unread_messages"] == 2
    
    # Mark remaining messages as read using bulk endpoint
    bulk_request = {
        "ids": message_ids[1:]  # Mark remaining 2 messages
    }
    
    bulk_response = await async_api_client.post(
        "/api/v1/messages/bulk-mark-as-read",
        headers=student_data["headers"],
        json=bulk_request
    )
    
    assert bulk_response.status_code == 200
    
    # Verify unread count is now 0
    get_homework_response_final = await async_api_client.get(
        f"/api/v1/homework/{homework['id']}",
        headers=student_data["headers"]
    )
    
    assert get_homework_response_final.status_code == 200
    homework_final = get_homework_response_final.json()
    assert homework_final["unread_messages"] == 0 