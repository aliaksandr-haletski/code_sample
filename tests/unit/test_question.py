import pytest
import jwt
from datetime import datetime, timedelta, timezone
from httpx import AsyncClient
from sqlalchemy import select
from server.book.models.book import Question
from server.user.services.jwt_auth_service import SettingsJWT
from server.user.mixins.user import UserCRUD
from server.core.postgres.setup_db import async_session
from server.book.enums.book_enums import QuestionStatusEnum
from server.user.models.user import StudentMentor
from server.user.services.jwt_auth_service import SettingsJWT
from server.user.enums.user_enums import UserTypeEnum
from tests.conftest import generate_unique_email, generate_unique_phone, create_test_user_with_token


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
async def test_question_create(async_api_client: AsyncClient, student_with_mentor, admin_token, test_books):
    """Test creating a question"""
    # Create a verse first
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
    question_data = {
        "title": "Test Question",
        "verse_id": verse_id,
        "mentor_id": mentor_id
    }
    
    question_response = await async_api_client.post(
        "/api/v1/questions/",
        json=question_data,
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert question_response.status_code == 200
    question = question_response.json()
    assert question["title"] == "Test Question"
    assert question["verse_id"] == verse_id
    assert question["status"] == QuestionStatusEnum.in_discussion.value
    
    # Verify notification was created for the mentor
    # Get mentor_id from question (already validated in question creation)
    mentor_id = question["mentor_id"]
    assert mentor_id is not None
    
    # Create mentor token
    jwt_settings = SettingsJWT()
    async with async_session() as session:
        mentor_user = await UserCRUD.get_first_by_filter({"id": mentor_id}, session=session)
        assert mentor_user is not None
        
        from tests.conftest import create_jwt_token
        mentor_token = create_jwt_token(
            mentor_id,
            mentor_user.email,
            mentor_user.type_.value,
            jwt_settings.JWT_SECRET_KEY,
            jwt_settings.JWT_ALGORITHM
        )
    
    notifications_response = await async_api_client.get(
        "/api/v1/notifications/",
        headers={"Authorization": f"Bearer {mentor_token}"}
    )
    assert notifications_response.status_code == 200
    notifications = notifications_response.json()
    assert "items" in notifications or isinstance(notifications, list)
    
    # Handle pagination response format
    if "items" in notifications:
        notifications_list = notifications["items"]
    else:
        notifications_list = notifications
    
    # Find notification related to this question
    question_notification = None
    for notification in notifications_list:
        if notification.get("question_id") == question["id"]:
            question_notification = notification
            break
    
    assert question_notification is not None, "Notification for question should be created"
    assert question_notification["title"] == "New Question asked"
    assert "Test Question" in question_notification["message"]
    assert question_notification["question_id"] == question["id"]
    assert question_notification["is_read"] is False


@pytest.mark.asyncio
async def test_questions_read(async_api_client: AsyncClient, student_with_mentor, test_books):
    """Test reading questions"""
    # Create a question first
    book_id = test_books[0]["id"]
    
    # Create chapter and verse
    chapter_response = await async_api_client.post(
        "/api/v1/chapters/",
        json={
            "name": "Test Chapter",
            "order": 1,
            "book_id": book_id
        },
        headers={"Authorization": f"Bearer {student_with_mentor}"}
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
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    verse_id = verse_response.json()["id"]
    
    # Get mentor_id for the question
    mentor_id = await get_mentor_id_from_token(student_with_mentor)
    
    # Create question
    question_response = await async_api_client.post(
        "/api/v1/questions/",
        json={
            "title": "Test Question for Read",
            "verse_id": verse_id,
            "mentor_id": mentor_id
        },
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert question_response.status_code == 200
    
    # Read questions
    questions_response = await async_api_client.get(
        "/api/v1/questions/",
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert questions_response.status_code == 200
    questions_data = questions_response.json()
    assert "items" in questions_data
    assert "total" in questions_data
    assert "page" in questions_data
    assert "size" in questions_data
    assert "pages" in questions_data
    questions = questions_data["items"]
    assert len(questions) >= 1


@pytest.mark.asyncio
async def test_question_update(async_api_client: AsyncClient, student_with_mentor, admin_token, test_books):
    """Test updating a question"""
    # Create a question first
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
            "title": "Original Title",
            "verse_id": verse_id,
            "mentor_id": mentor_id
        },
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert question_response.status_code == 200
    question_id = question_response.json()["id"]
    
    # Update question
    update_data = {
        "title": "Updated Title"
    }
    
    update_response = await async_api_client.put(
        f"/api/v1/questions/{question_id}",
        json=update_data,
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert update_response.status_code == 200
    updated_question = update_response.json()
    assert updated_question["title"] == "Updated Title"


@pytest.mark.asyncio
async def test_question_delete(async_api_client: AsyncClient, student_with_mentor, admin_token, test_books):
    """Test deleting a question"""
    # Create a question first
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
            "title": "Question to Delete",
            "verse_id": verse_id,
            "mentor_id": mentor_id
        },
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert question_response.status_code == 200
    question_id = question_response.json()["id"]
    
    # Delete question
    delete_response = await async_api_client.delete(
        f"/api/v1/questions/{question_id}",
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert delete_response.status_code == 200
    
    # Verify question is deleted
    get_response = await async_api_client.get(
        f"/api/v1/questions/{question_id}",
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert get_response.status_code == 404


@pytest.mark.asyncio
async def test_question_create_with_mentor_success(async_api_client: AsyncClient, student_with_mentor, test_books):
    """Test creating a question with a user who has a mentor (should succeed)"""
    # Create a verse first
    book_id = test_books[0]["id"]
    
    # Create chapter
    chapter_response = await async_api_client.post(
        "/api/v1/chapters/",
        json={
            "name": "Test Chapter",
            "order": 1,
            "book_id": book_id
        },
        headers={"Authorization": f"Bearer {student_with_mentor}"}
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
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert verse_response.status_code == 200
    verse_id = verse_response.json()["id"]
    
    # Get mentor_id for the question
    mentor_id = await get_mentor_id_from_token(student_with_mentor)
    
    # Create question (should succeed because user has mentor)
    question_data = {
        "title": "Test Question with Mentor",
        "verse_id": verse_id,
        "mentor_id": mentor_id
    }
    
    question_response = await async_api_client.post(
        "/api/v1/questions/",
        json=question_data,
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert question_response.status_code == 200
    question = question_response.json()
    assert question["title"] == "Test Question with Mentor"


@pytest.mark.asyncio
async def test_question_create_without_mentor_fails(async_api_client: AsyncClient, student_without_mentor, test_books):
    """Test creating a question with a user who doesn't have a mentor (should fail)"""
    # Create a verse first
    book_id = test_books[0]["id"]

    # Create chapter
    chapter_response = await async_api_client.post(
        "/api/v1/chapters/",
        json={
            "name": "Test Chapter",
            "order": 1,
            "book_id": book_id
        },
        headers={"Authorization": f"Bearer {student_without_mentor}"}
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
        headers={"Authorization": f"Bearer {student_without_mentor}"}
    )
    assert verse_response.status_code == 200
    verse_id = verse_response.json()["id"]

    # Create question (should fail because user doesn't have mentor)
    question_data = {
        "title": "Test Question without Mentor",
        "verse_id": verse_id,
        "mentor_id": 1
    }

    question_response = await async_api_client.post(
        "/api/v1/questions/",
        json=question_data,
        headers={"Authorization": f"Bearer {student_without_mentor}"}
    )
    assert question_response.status_code == 403
    assert "Only students (users with mentors) can perform this action" in question_response.json()["detail"]


@pytest.mark.asyncio
async def test_question_delete_cascades_messages(async_api_client: AsyncClient, student_with_mentor, admin_token, test_books):
    """Test that deleting a question also deletes all related messages"""
    # Create a question first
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
            "title": "Question with Messages",
            "verse_id": verse_id,
            "mentor_id": mentor_id
        },
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert question_response.status_code == 200
    question_id = question_response.json()["id"]
    
    # Create multiple messages for this question
    message1_response = await async_api_client.post(
        "/api/v1/messages/",
        json={
            "content": "First message",
            "question_id": question_id,
            "to_user_id": 1
        },
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert message1_response.status_code == 200
    message1_id = message1_response.json()["id"]
    
    message2_response = await async_api_client.post(
        "/api/v1/messages/",
        json={
            "content": "Second message",
            "question_id": question_id,
            "to_user_id": 1
        },
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert message2_response.status_code == 200
    message2_id = message2_response.json()["id"]
    
    # Verify messages exist
    messages_response = await async_api_client.get(
        f"/api/v1/messages/?question_id={question_id}",
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert messages_response.status_code == 200
    messages_data = messages_response.json()
    assert "items" in messages_data
    messages = messages_data["items"]
    assert len(messages) == 2
    
    # Delete the question
    delete_response = await async_api_client.delete(
        f"/api/v1/questions/{question_id}",
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert delete_response.status_code == 200
    
    # Verify question is deleted
    question_get_response = await async_api_client.get(
        f"/api/v1/questions/{question_id}",
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert question_get_response.status_code == 404
    
    # Verify all related messages are also deleted
    message1_get_response = await async_api_client.get(
        f"/api/v1/messages/{message1_id}",
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert message1_get_response.status_code == 404
    
    message2_get_response = await async_api_client.get(
        f"/api/v1/messages/{message2_id}",
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert message2_get_response.status_code == 404 


@pytest.mark.asyncio
async def test_questions_filter_by_chapter_id(async_api_client: AsyncClient, student_with_mentor, admin_token, test_books):
    """Test filtering questions by chapter_id"""
    # Create verses in different chapters
    book_id = test_books[0]["id"]
    
    # Create first chapter and verse
    chapter1_response = await async_api_client.post(
        "/api/v1/chapters/",
        json={
            "name": "Chapter 1",
            "order": 1,
            "book_id": book_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert chapter1_response.status_code == 200
    chapter1_id = chapter1_response.json()["id"]
    
    verse1_response = await async_api_client.post(
        "/api/v1/verses/",
        json={
            "name": "Verse 1",
            "order": 1,
            "number": 1,
            "text": "Verse 1 text",
            "book_id": book_id,
            "chapter_id": chapter1_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert verse1_response.status_code == 200
    verse1_id = verse1_response.json()["id"]
    
    # Create second chapter and verse
    chapter2_response = await async_api_client.post(
        "/api/v1/chapters/",
        json={
            "name": "Chapter 2",
            "order": 2,
            "book_id": book_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert chapter2_response.status_code == 200
    chapter2_id = chapter2_response.json()["id"]
    
    verse2_response = await async_api_client.post(
        "/api/v1/verses/",
        json={
            "name": "Verse 2",
            "order": 1,
            "number": 1,
            "text": "Verse 2 text",
            "book_id": book_id,
            "chapter_id": chapter2_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert verse2_response.status_code == 200
    verse2_id = verse2_response.json()["id"]
    
    # Get mentor_id for the questions
    mentor_id = await get_mentor_id_from_token(student_with_mentor)
    
    # Create questions for both verses
    question1_response = await async_api_client.post(
        "/api/v1/questions/",
        json={
            "title": "Question 1",
            "verse_id": verse1_id,
            "mentor_id": mentor_id
        },
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert question1_response.status_code == 200
    
    question2_response = await async_api_client.post(
        "/api/v1/questions/",
        json={
            "title": "Question 2",
            "verse_id": verse2_id,
            "mentor_id": mentor_id
        },
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert question2_response.status_code == 200
    
    # Test filtering by chapter_id
    questions_response = await async_api_client.get(
        f"/api/v1/questions/?chapter_id={chapter1_id}",
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert questions_response.status_code == 200
    questions_data = questions_response.json()
    questions = questions_data["items"]
    
    # Should return only questions from chapter 1
    assert len(questions) == 1
    assert questions[0]["title"] == "Question 1"
    
    # Test filtering by chapter_id 2
    questions_response2 = await async_api_client.get(
        f"/api/v1/questions/?chapter_id={chapter2_id}",
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert questions_response2.status_code == 200
    questions2_data = questions_response2.json()
    questions2 = questions2_data["items"]
    
    # Should return only questions from chapter 2
    assert len(questions2) == 1
    assert questions2[0]["title"] == "Question 2"
    
    # Test combining chapter_id with other filters
    questions_response3 = await async_api_client.get(
        f"/api/v1/questions/?chapter_id={chapter1_id}&status=in_discussion",
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert questions_response3.status_code == 200
    questions3_data = questions_response3.json()
    questions3 = questions3_data["items"]
    
    # Should return questions from chapter 1 with in_discussion status
    assert len(questions3) == 1
    assert questions3[0]["title"] == "Question 1"
    assert questions3[0]["status"] == "in_discussion" 


@pytest.mark.asyncio
async def test_question_update_status_validation(async_api_client: AsyncClient, student_with_mentor, admin_token, test_books):
    """Test that PUT request validates status field against QuestionStatusEnum values"""
    # Create a book, chapter, and verse
    book_id = test_books[0]["id"]
    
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
    
    # Create a question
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
    
    # Test valid status values
    valid_statuses = ["in_discussion", "done"]
    for status in valid_statuses:
        update_response = await async_api_client.put(
            f"/api/v1/questions/{question_id}",
            json={"status": status},
            headers={"Authorization": f"Bearer {student_with_mentor}"}
        )
        assert update_response.status_code == 200
        assert update_response.json()["status"] == status
    
    # Test invalid status value
    invalid_status_response = await async_api_client.put(
        f"/api/v1/questions/{question_id}",
        json={"status": "invalid_status"},
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert invalid_status_response.status_code == 422
    error_detail = invalid_status_response.json()["detail"]
    assert "Invalid status value" in error_detail
    assert "in_discussion" in error_detail
    assert "done" in error_detail
    
    # Test updating other fields without status (should work)
    update_response = await async_api_client.put(
        f"/api/v1/questions/{question_id}",
        json={"title": "Updated Title"},
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert update_response.status_code == 200
    assert update_response.json()["title"] == "Updated Title" 


@pytest.mark.asyncio
async def test_questions_filter_by_is_archived(async_api_client: AsyncClient, student_with_mentor, test_books):
    """Test filtering questions by is_archived field"""
    # Create a question first
    book_id = test_books[0]["id"]
    
    # Create chapter and verse
    chapter_response = await async_api_client.post(
        "/api/v1/chapters/",
        json={
            "name": "Test Chapter for Archive",
            "order": 1,
            "book_id": book_id
        },
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    chapter_id = chapter_response.json()["id"]
    
    verse_response = await async_api_client.post(
        "/api/v1/verses/",
        json={
            "name": "Test Verse for Archive",
            "order": 1,
            "number": 1,
            "text": "Test verse text for archive",
            "book_id": book_id,
            "chapter_id": chapter_id
        },
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    verse_id = verse_response.json()["id"]
    
    # Get mentor_id and student_id for the question
    mentor_id = await get_mentor_id_from_token(student_with_mentor)
    
    # Get student_id from token
    jwt_settings = SettingsJWT()
    token_payload = jwt.decode(student_with_mentor, jwt_settings.JWT_SECRET_KEY, algorithms=[jwt_settings.JWT_ALGORITHM])
    student_id = token_payload["user_id"]
    
    # Create two questions - one archived, one not archived
    async with async_session() as session:
        # Create non-archived question
        question1 = Question(
            title="Test Question Not Archived",
            verse_id=verse_id,
            student_id=student_id,  # Use real student ID from token
            mentor_id=mentor_id,
            status=QuestionStatusEnum.in_discussion.value,
            is_archived=False
        )
        session.add(question1)
        
        # Create archived question
        question2 = Question(
            title="Test Question Archived",
            verse_id=verse_id,
            student_id=student_id,  # Use real student ID from token
            mentor_id=mentor_id,
            status=QuestionStatusEnum.done.value,
            is_archived=True
        )
        session.add(question2)
        
        await session.commit()
        await session.refresh(question1)
        await session.refresh(question2)
    
    # Test filtering by is_archived=False
    response = await async_api_client.get(
        "/api/v1/questions/?is_archived=false",
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert response.status_code == 200
    questions_data = response.json()
    questions = questions_data["items"]
    
    # Should find the non-archived question
    non_archived_questions = [q for q in questions if q["title"] == "Test Question Not Archived"]
    assert len(non_archived_questions) >= 1
    
    # Test filtering by is_archived=True
    response = await async_api_client.get(
        "/api/v1/questions/?is_archived=true",
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert response.status_code == 200
    questions_data = response.json()
    questions = questions_data["items"]
    
    # Should find the archived question
    archived_questions = [q for q in questions if q["title"] == "Test Question Archived"]
    assert len(archived_questions) >= 1
    
    # Test without filter (should return both)
    response = await async_api_client.get(
        "/api/v1/questions/",
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert response.status_code == 200
    questions_data = response.json()
    questions = questions_data["items"]
    
    # Should find both questions
    both_questions = [q for q in questions if "Test Question" in q["title"]]
    assert len(both_questions) >= 2


@pytest.mark.asyncio
async def test_questions_filter_by_active_student_mentor_relationship(async_api_client: AsyncClient, test_user_pair, test_books, admin_token):
    """Test filtering questions by active student-mentor relationships"""
    # Create test users
    student_data = test_user_pair["student"]
    mentor_data = test_user_pair["mentor"]
    
    # Create verse for questions
    book_id = test_books[0]["id"]
    chapter_response = await async_api_client.post(
        "/api/v1/chapters/",
        json={
            "name": "Test Chapter for Active Filter",
            "order": 1,
            "book_id": book_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    chapter_id = chapter_response.json()["id"]
    
    verse_response = await async_api_client.post(
        "/api/v1/verses/",
        json={
            "name": "Test Verse for Active Filter",
            "order": 1,
            "number": 1,
            "text": "Test verse text",
            "book_id": book_id,
            "chapter_id": chapter_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    verse_id = verse_response.json()["id"]
    
    async with async_session() as session:
        # Create active StudentMentor relationship
        active_relationship = StudentMentor(
            student_id=student_data["user"].id,
            mentor_id=mentor_data["user"].id,
            is_active=True
        )
        session.add(active_relationship)
        
        # Create another student and mentor for inactive relationship
        student2_email = generate_unique_email("student2")
        student2_phone = generate_unique_phone()
        student2, _ = await create_test_user_with_token(
            session, student2_email, student2_phone, UserTypeEnum.user, "Student2", "Test"
        )
        
        mentor2_email = generate_unique_email("mentor2")
        mentor2_phone = generate_unique_phone()
        mentor2, _ = await create_test_user_with_token(
            session, mentor2_email, mentor2_phone, UserTypeEnum.mentor, "Mentor2", "Test"
        )
        
        # Create inactive StudentMentor relationship
        inactive_relationship = StudentMentor(
            student_id=student2.id,
            mentor_id=mentor2.id,
            is_active=False
        )
        session.add(inactive_relationship)
        
        # Create student without relationship
        student3_email = generate_unique_email("student3")
        student3_phone = generate_unique_phone()
        student3, _ = await create_test_user_with_token(
            session, student3_email, student3_phone, UserTypeEnum.user, "Student3", "Test"
        )
        
        await session.commit()
        
        # Create questions for each scenario
        # Question with active relationship
        question_active = Question(
            title="Question with Active Relationship",
            verse_id=verse_id,
            student_id=student_data["user"].id,
            mentor_id=mentor_data["user"].id,
            status=QuestionStatusEnum.in_discussion.value,
            is_archived=False
        )
        session.add(question_active)
        
        # Question with inactive relationship
        question_inactive = Question(
            title="Question with Inactive Relationship",
            verse_id=verse_id,
            student_id=student2.id,
            mentor_id=mentor2.id,
            status=QuestionStatusEnum.in_discussion.value,
            is_archived=False
        )
        session.add(question_inactive)
        
        # Question without relationship
        question_no_relationship = Question(
            title="Question without Relationship",
            verse_id=verse_id,
            student_id=student3.id,
            mentor_id=None,
            status=QuestionStatusEnum.in_discussion.value,
            is_archived=False
        )
        session.add(question_no_relationship)
        
        await session.commit()
        await session.refresh(question_active)
        await session.refresh(question_inactive)
        await session.refresh(question_no_relationship)
    
    # Test filtering by active relationships (is_active_student_mentor=True)
    response = await async_api_client.get(
        "/api/v1/questions/",
        params={"is_active_student_mentor": "true"},
        headers=student_data["headers"]
    )
    assert response.status_code == 200
    questions_data = response.json()
    questions = questions_data["items"]
    
    # Should find question with active relationship
    active_questions = [q for q in questions if q["title"] == "Question with Active Relationship"]
    assert len(active_questions) == 1, "Question with active relationship should be returned"
    
    # Should NOT find question with inactive relationship
    inactive_questions = [q for q in questions if q["title"] == "Question with Inactive Relationship"]
    assert len(inactive_questions) == 0, "Question with inactive relationship should NOT be returned"
    
    # Should NOT find question without relationship
    no_relationship_questions = [q for q in questions if q["title"] == "Question without Relationship"]
    assert len(no_relationship_questions) == 0, "Question without relationship should NOT be returned"


@pytest.mark.asyncio
async def test_questions_filter_by_inactive_student_mentor_relationship(async_api_client: AsyncClient, test_user_pair, test_books, admin_token):
    """Test that questions with inactive relationships are filtered out when is_active_student_mentor=True"""
    # Create test users
    student_data = test_user_pair["student"]
    mentor_data = test_user_pair["mentor"]
    
    # Create verse for questions
    book_id = test_books[0]["id"]
    chapter_response = await async_api_client.post(
        "/api/v1/chapters/",
        json={
            "name": "Test Chapter for Inactive Filter",
            "order": 1,
            "book_id": book_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    chapter_id = chapter_response.json()["id"]
    
    verse_response = await async_api_client.post(
        "/api/v1/verses/",
        json={
            "name": "Test Verse for Inactive Filter",
            "order": 1,
            "number": 1,
            "text": "Test verse text",
            "book_id": book_id,
            "chapter_id": chapter_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    verse_id = verse_response.json()["id"]
    
    async with async_session() as session:
        # Create inactive StudentMentor relationship
        inactive_relationship = StudentMentor(
            student_id=student_data["user"].id,
            mentor_id=mentor_data["user"].id,
            is_active=False
        )
        session.add(inactive_relationship)
        await session.commit()
        
        # Create question with inactive relationship
        question_inactive = Question(
            title="Question with Inactive Relationship Only",
            verse_id=verse_id,
            student_id=student_data["user"].id,
            mentor_id=mentor_data["user"].id,
            status=QuestionStatusEnum.in_discussion.value,
            is_archived=False
        )
        session.add(question_inactive)
        await session.commit()
        await session.refresh(question_inactive)
    
    # Test filtering by active relationships (is_active_student_mentor=True)
    # Question with inactive relationship should NOT be returned
    response = await async_api_client.get(
        "/api/v1/questions/",
        params={"is_active_student_mentor": "true"},
        headers=student_data["headers"]
    )
    assert response.status_code == 200
    questions_data = response.json()
    questions = questions_data["items"]
    
    # Should NOT find question with inactive relationship
    inactive_questions = [q for q in questions if q["title"] == "Question with Inactive Relationship Only"]
    assert len(inactive_questions) == 0, "Question with inactive relationship should NOT be returned when filtering for active relationships"


@pytest.mark.asyncio
async def test_questions_archived_sorting_order(async_api_client: AsyncClient, student_with_mentor, test_books, admin_token):
    """Test that archived questions are always sorted to the end regardless of other sorting criteria"""
    # Get book_id from test_books
    book_id = test_books[0]["id"]
    
    # Create chapter
    chapter_response = await async_api_client.post(
        "/api/v1/chapters/",
        json={
            "name": "Test Chapter for Sorting",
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
            "name": "Test Verse for Sorting",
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
    
    # Get student ID from token
    jwt_settings = SettingsJWT()
    token_payload = jwt.decode(student_with_mentor, jwt_settings.JWT_SECRET_KEY, algorithms=[jwt_settings.JWT_ALGORITHM])
    student_id = token_payload["user_id"]
    
    # Get mentor_id from student relationship
    async with async_session() as session:
        from server.user.models.user import StudentMentor
        from sqlalchemy import select
        mentor_result = await session.execute(
            select(StudentMentor.mentor_id).where(StudentMentor.student_id == student_id)
        )
        mentor_id = mentor_result.scalar_one_or_none()
        if not mentor_id:
            pytest.skip("No mentor relationship found for student")
    
    async with async_session() as session:
        # Create archived question with newer date
        archived_question = Question(
            title="A Archived Question",
            verse_id=verse_id,
            student_id=student_id,
            mentor_id=mentor_id,
            status=QuestionStatusEnum.in_discussion.value,
            is_archived=True,
            created_at=datetime.now()  # Use naive datetime
        )
        session.add(archived_question)
        
        # Create non-archived question with older date
        non_archived_question = Question(
            title="Z Non-Archived Question",
            verse_id=verse_id,
            student_id=student_id,
            mentor_id=mentor_id,
            status=QuestionStatusEnum.in_discussion.value,
            is_archived=False,
            created_at=datetime.now() - timedelta(hours=1)  # Use naive datetime
        )
        session.add(non_archived_question)
        
        await session.commit()
        await session.refresh(archived_question)
        await session.refresh(non_archived_question)
    
    # Test sorting by created_at desc (newest first) - archived should still be at the end
    response = await async_api_client.get(
        "/api/v1/questions/?sort_order=desc",
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert response.status_code == 200
    questions_data = response.json()
    questions = questions_data["items"]
    
    # Find our test questions
    test_questions = [q for q in questions if "Test Question" in q["title"] or "Archived Question" in q["title"] or "Non-Archived Question" in q["title"]]
    assert len(test_questions) >= 2
    
    # Find our specific questions
    archived_found = None
    non_archived_found = None
    for q in test_questions:
        if q["title"] == "A Archived Question":
            archived_found = q
        elif q["title"] == "Z Non-Archived Question":
            non_archived_found = q
    
    assert archived_found is not None
    assert non_archived_found is not None
    
    # Archived question should come after non-archived question
    archived_index = test_questions.index(archived_found)
    non_archived_index = test_questions.index(non_archived_found)
    assert archived_index > non_archived_index, "Archived question should be sorted to the end"
    
    # Test sorting by created_at asc - archived should still be at the end
    response = await async_api_client.get(
        "/api/v1/questions/?sort_order=asc",
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert response.status_code == 200
    questions_data = response.json()
    questions = questions_data["items"]
    
    # Find our test questions again
    test_questions = [q for q in questions if "Test Question" in q["title"] or "Archived Question" in q["title"] or "Non-Archived Question" in q["title"]]
    
    # Find our specific questions
    archived_found = None
    non_archived_found = None
    for q in test_questions:
        if q["title"] == "A Archived Question":
            archived_found = q
        elif q["title"] == "Z Non-Archived Question":
            non_archived_found = q
    
    assert archived_found is not None
    assert non_archived_found is not None
    
    # Archived question should still be at the end even with asc sorting
    archived_index = test_questions.index(archived_found)
    non_archived_index = test_questions.index(non_archived_found)
    assert archived_index > non_archived_index, "Archived question should be sorted to the end even with asc sorting"


@pytest.mark.asyncio
async def test_question_unread_messages_count(async_api_client: AsyncClient, student_with_mentor, admin_token, test_books):
    """Test that questions include unread_messages count"""
    # Create a question first
    book_id = test_books[0]["id"]
    
    # Create chapter and verse
    chapter_response = await async_api_client.post(
        "/api/v1/chapters/",
        json={
            "name": "Test Chapter for Unread",
            "order": 1,
            "book_id": book_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert chapter_response.status_code == 200
    chapter_id = chapter_response.json()["id"]
    
    verse_response = await async_api_client.post(
        "/api/v1/verses/",
        json={
            "name": "Test Verse for Unread",
            "order": 1,
            "number": 1,
            "text": "Test verse text for unread",
            "book_id": book_id,
            "chapter_id": chapter_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert verse_response.status_code == 200
    verse_id = verse_response.json()["id"]
    
    # Get mentor_id for the question
    mentor_id = await get_mentor_id_from_token(student_with_mentor)
    
    # Get student_id from token
    jwt_settings = SettingsJWT()
    token_payload = jwt.decode(student_with_mentor, jwt_settings.JWT_SECRET_KEY, algorithms=[jwt_settings.JWT_ALGORITHM])
    student_id = token_payload["user_id"]
    
    # Create question
    question_response = await async_api_client.post(
        "/api/v1/questions/",
        json={
            "title": "Test Question for Unread Messages",
            "verse_id": verse_id,
            "mentor_id": mentor_id
        },
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert question_response.status_code == 200
    question_id = question_response.json()["id"]
    
    # Initially, question should have 0 unread messages
    question_get_response = await async_api_client.get(
        f"/api/v1/questions/{question_id}",
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert question_get_response.status_code == 200
    question_data = question_get_response.json()
    assert "unread_messages" in question_data
    assert question_data["unread_messages"] == 0
    
    # Create unread messages for the question (from mentor to student)
    # We need to use a token from the mentor, not admin
    # Let's create a mentor user and get their token
    from server.user.services.jwt_auth_service import TokenService
    
    # Get mentor user from the relationship
    async with async_session() as session:
        from sqlalchemy import select
        from server.user.models.user import StudentMentor
        result = await session.execute(
            select(StudentMentor)
            .where(StudentMentor.student_id == student_id)
            .where(StudentMentor.is_active == True)
        )
        relationship = result.scalar_one_or_none()
        mentor_user_id = relationship.mentor_id
        
        # Get mentor user
        from server.user.mixins.user import UserCRUD
        mentor_user = await UserCRUD.get_first_by_filter({"id": mentor_user_id}, session)
        
        # Create mentor token
        mentor_token = await TokenService.encode_user_jwt(mentor_user)
    
    message1_response = await async_api_client.post(
        "/api/v1/messages/",
        json={
            "content": "First unread message",
            "question_id": question_id,
            "to_user_id": student_id,
            "is_read": False
        },
        headers={"Authorization": f"Bearer {mentor_token}"}  # Using mentor token
    )
    assert message1_response.status_code == 200
    
    message2_response = await async_api_client.post(
        "/api/v1/messages/",
        json={
            "content": "Second unread message",
            "question_id": question_id,
            "to_user_id": student_id,
            "is_read": False
        },
        headers={"Authorization": f"Bearer {mentor_token}"}  # Using mentor token
    )
    assert message2_response.status_code == 200
    
    # Create a read message (should not count)
    message3_response = await async_api_client.post(
        "/api/v1/messages/",
        json={
            "content": "Read message",
            "question_id": question_id,
            "to_user_id": student_id,
            "is_read": True
        },
        headers={"Authorization": f"Bearer {mentor_token}"}  # Using mentor token
    )
    assert message3_response.status_code == 200
    
    # Now question should have 2 unread messages for the student
    question_get_response = await async_api_client.get(
        f"/api/v1/questions/{question_id}",
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert question_get_response.status_code == 200
    question_data = question_get_response.json()
    assert question_data["unread_messages"] == 2
    
    # Test in questions list endpoint
    questions_response = await async_api_client.get(
        "/api/v1/questions/",
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert questions_response.status_code == 200
    questions_data = questions_response.json()
    questions = questions_data["items"]
    
    # Find our test question in the list
    test_question = next((q for q in questions if q["id"] == question_id), None)
    assert test_question is not None
    assert test_question["unread_messages"] == 2
    
    # Test that mentor sees different unread count (should be 0 since messages are TO student)
    mentor_questions_response = await async_api_client.get(
        "/api/v1/questions/",
        headers={"Authorization": f"Bearer {mentor_token}"}
    )
    assert mentor_questions_response.status_code == 200
    mentor_questions_data = mentor_questions_response.json()
    mentor_questions = mentor_questions_data["items"]
    
    # Find our test question in mentor's list
    mentor_test_question = next((q for q in mentor_questions if q["id"] == question_id), None)
    assert mentor_test_question is not None
    assert mentor_test_question["unread_messages"] == 0  # Mentor has no unread messages


@pytest.mark.asyncio
async def test_questions_filter_by_unread_messages(async_api_client: AsyncClient, student_with_mentor, admin_token, test_books):
    """Test filtering questions by unread messages"""
    # Create a question first
    book_id = test_books[0]["id"]
    
    # Create chapter and verse
    chapter_response = await async_api_client.post(
        "/api/v1/chapters/",
        json={
            "name": "Test Chapter for Filter",
            "order": 1,
            "book_id": book_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert chapter_response.status_code == 200
    chapter_id = chapter_response.json()["id"]
    
    verse_response = await async_api_client.post(
        "/api/v1/verses/",
        json={
            "name": "Test Verse for Filter",
            "order": 1,
            "number": 1,
            "text": "Test verse text for filter",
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
            "title": "Test Question for Filter",
            "verse_id": verse_id,
            "mentor_id": mentor_id
        },
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert question_response.status_code == 200
    question_id = question_response.json()["id"]
    
    # Test filter for questions with unread messages (should be empty initially)
    unread_questions_response = await async_api_client.get(
        "/api/v1/questions/?has_unread_messages=true",
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert unread_questions_response.status_code == 200
    unread_questions_data = unread_questions_response.json()
    unread_questions = unread_questions_data["items"]
    
    # Initially should have no questions with unread messages
    test_question_in_unread = next((q for q in unread_questions if q["id"] == question_id), None)
    assert test_question_in_unread is None
    
    # Test filter for questions without unread messages (should include our question)
    no_unread_questions_response = await async_api_client.get(
        "/api/v1/questions/?has_unread_messages=false",
        headers={"Authorization": f"Bearer {student_with_mentor}"}
    )
    assert no_unread_questions_response.status_code == 200
    no_unread_questions_data = no_unread_questions_response.json()
    no_unread_questions = no_unread_questions_data["items"]
    
    # Should include our question since it has no unread messages
    test_question_in_no_unread = next((q for q in no_unread_questions if q["id"] == question_id), None)
    assert test_question_in_no_unread is not None
    assert test_question_in_no_unread["unread_messages"] == 0

