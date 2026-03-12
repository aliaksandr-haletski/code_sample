import pytest
import jwt
from datetime import datetime, timedelta, timezone
from httpx import AsyncClient
from sqlalchemy import select

from server.book.enums.book_enums import HomeworkStatusEnum, QuestionStatusEnum
from server.book.models.book import Question
from server.book.models.homework import Homework
from server.user.models.user import User, UserTypeEnum
from server.user.services.jwt_auth_service import SettingsJWT
from server.core.postgres.setup_db import async_session


@pytest.mark.asyncio
async def test_get_student_mentors_unauthorized(async_api_client: AsyncClient):
    """Test getting student-mentor relationships without authentication"""
    response = await async_api_client.get("/api/v1/mentors/student-mentors/")
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_get_student_mentors_as_student(student_with_mentor, async_api_client: AsyncClient):
    """Test getting student-mentor relationships as a student"""
    student_token = student_with_mentor
    
    response = await async_api_client.get(
        "/api/v1/mentors/student-mentors/",
        headers={"Authorization": f"Bearer {student_token}"}
    )
    assert response.status_code == 200
    
    data = response.json()
    assert "items" in data
    assert len(data["items"]) >= 1
    
    # Check that the relationship belongs to the student
    relationship = data["items"][0]
    
    # Get student profile to verify
    profile_response = await async_api_client.get(
        "/api/v1/user/profile/",
        headers={"Authorization": f"Bearer {student_token}"}
    )
    student_id = profile_response.json()["id"]
    assert relationship["student_id"] == student_id


@pytest.mark.asyncio
async def test_get_my_mentors(student_with_mentor, async_api_client: AsyncClient):
    """Test getting current user's mentors with mentor details"""
    student_token = student_with_mentor
    
    response = await async_api_client.get(
        "/api/v1/mentors/student-mentors/my/mentors",
        headers={"Authorization": f"Bearer {student_token}"}
    )
    assert response.status_code == 200
    
    data = response.json()
    assert "items" in data
    assert len(data["items"]) >= 1
    
    # Check that the mentor is correct
    relationship = data["items"][0]
    
    # Get student profile to verify
    profile_response = await async_api_client.get(
        "/api/v1/user/profile/",
        headers={"Authorization": f"Bearer {student_token}"}
    )
    student_id = profile_response.json()["id"]
    assert relationship["student_id"] == student_id
    
    # Check that mentor object is present with required fields
    assert "mentor" in relationship
    mentor = relationship["mentor"]
    assert "id" in mentor
    assert "first_name" in mentor
    assert "last_name" in mentor
    assert "active" in mentor
    assert isinstance(mentor["id"], int)
    assert isinstance(mentor["first_name"], str)
    assert isinstance(mentor["last_name"], str)
    assert isinstance(mentor["active"], bool)


@pytest.mark.asyncio
async def test_get_my_students(async_api_client: AsyncClient, test_user_pair):
    """Test getting current user's students with student details as a mentor"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    
    # First create a relationship
    await async_api_client.post(
        "/api/v1/mentors/student-mentors/",
        headers=mentor_data["headers"],
        json={
            "student_id": student_data["user"].id,
            "mentor_id": mentor_data["user"].id,
            "is_active": True,
            "notes": "Test relationship"
        }
    )
    
    # Get mentor's students
    response = await async_api_client.get(
        "/api/v1/mentors/student-mentors/my/students",
        headers=mentor_data["headers"]
    )
    assert response.status_code == 200
    
    data = response.json()
    assert "items" in data
    assert len(data["items"]) >= 1
    
    # Check that the student is correct
    relationship = data["items"][0]
    assert relationship["mentor_id"] == mentor_data["user"].id
    
    # Check that student object is present with required fields
    assert "student" in relationship
    student = relationship["student"]
    assert "id" in student
    assert "first_name" in student
    assert "last_name" in student
    assert "active" in student
    assert isinstance(student["id"], int)
    assert isinstance(student["first_name"], str)
    assert isinstance(student["last_name"], str)
    assert isinstance(student["active"], bool)


@pytest.mark.asyncio
async def test_create_student_mentor_as_admin(async_api_client: AsyncClient, test_admin_user, test_student_user):
    """Test creating student-mentor relationship as admin"""
    admin_data = test_admin_user
    student_data = test_student_user
    
    # Create relationship
    response = await async_api_client.post(
        "/api/v1/mentors/student-mentors/",
        headers=admin_data["headers"],
        json={
            "student_id": student_data["user"].id,
            "mentor_id": admin_data["user"].id,
            "is_active": True,
            "notes": "Test relationship"
        }
    )
    assert response.status_code == 200
    
    data = response.json()
    assert data["student_id"] == student_data["user"].id
    assert data["mentor_id"] == admin_data["user"].id
    assert data["is_active"] is True
    assert data["notes"] == "Test relationship"


@pytest.mark.asyncio
async def test_update_student_mentor(async_api_client: AsyncClient, test_user_pair):
    """Test updating student-mentor relationship"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    
    # First create a relationship
    create_response = await async_api_client.post(
        "/api/v1/mentors/student-mentors/",
        headers=mentor_data["headers"],
        json={
            "student_id": student_data["user"].id,
            "mentor_id": mentor_data["user"].id,
            "is_active": True,
            "notes": "Original notes"
        }
    )
    assert create_response.status_code == 200
    relationship_id = create_response.json()["id"]
    
    # Update the relationship
    update_response = await async_api_client.put(
        f"/api/v1/mentors/student-mentors/{relationship_id}",
        headers=mentor_data["headers"],
        json={
            "notes": "Updated notes"
        }
    )
    assert update_response.status_code == 200
    
    data = update_response.json()
    assert data["notes"] == "Updated notes"


@pytest.mark.asyncio
async def test_delete_student_mentor(student_with_mentor, async_api_client: AsyncClient):
    """Test deleting student-mentor relationship"""
    # Get mentor token
    async with async_session() as session:
        # Get the mentor
        mentor_email = "mentor@example.com"
        result = await session.execute(select(User).where(User.email == mentor_email))
        mentor = result.scalars().first()
        
        if mentor:
            # Generate JWT token for mentor
            jwt_settings = SettingsJWT()
            payload = {
                "user_id": mentor.id,
                "email": mentor.email,
                "type": mentor.type_.value,
                "exp": datetime.now(timezone.utc) + timedelta(hours=24)
            }
            mentor_token = jwt.encode(payload, jwt_settings.JWT_SECRET_KEY, algorithm=jwt_settings.JWT_ALGORITHM)
            mentor_headers = {"Authorization": f"Bearer {mentor_token}"}
            
            # Get the relationship first
            response = await async_api_client.get(
                "/api/v1/mentors/student-mentors/",
                headers=mentor_headers
            )
            relationship_id = response.json()["items"][0]["id"]
            
            # Delete the relationship
            response = await async_api_client.delete(
                f"/api/v1/mentors/student-mentors/{relationship_id}",
                headers=mentor_headers
            )
            assert response.status_code == 200
            
            # Verify it's deleted
            response = await async_api_client.get(
                "/api/v1/mentors/student-mentors/",
                headers=mentor_headers
            )
            assert len(response.json()["items"]) == 0


@pytest.mark.asyncio
async def test_remove_student_from_mentor(async_api_client: AsyncClient, test_user_pair):
    """Test removing a student from mentor's list (set inactive, archive content, and send email)"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    
    # First create a relationship
    create_response = await async_api_client.post(
        "/api/v1/mentors/student-mentors/",
        headers=mentor_data["headers"],
        json={
            "student_id": student_data["user"].id,
            "mentor_id": mentor_data["user"].id,
            "is_active": True,
            "notes": "Test relationship for removal"
        }
    )
    assert create_response.status_code == 200
    relationship_id = create_response.json()["id"]
    
    # Create some questions and homeworks for this student-mentor relationship
    async with async_session() as session:
        # Create a question
        question = Question(
            title="Test Question",
            student_id=student_data["user"].id,
            mentor_id=mentor_data["user"].id,
            status=QuestionStatusEnum.in_discussion.value,
            is_archived=False
        )
        session.add(question)
        
        # Create a homework
        homework = Homework(
            title="Test Homework",
            description="Test homework description",
            student_id=student_data["user"].id,
            mentor_id=mentor_data["user"].id,
            status=HomeworkStatusEnum.assigned,
            is_archived=False
        )
        session.add(homework)
        
        await session.commit()
        await session.refresh(question)
        await session.refresh(homework)
        
        # Verify they are not archived initially
        assert question.is_archived is False
        assert homework.is_archived is False
    
    # Remove student from mentor's list
    response = await async_api_client.post(
        f"/api/v1/mentors/student-mentors/{relationship_id}/remove-student",
        headers=mentor_data["headers"]
    )
    assert response.status_code == 200
    
    data = response.json()
    assert data["id"] == relationship_id
    assert data["is_active"] is False  # Should be set to inactive, not deleted
    
    # Verify relationship still exists but is inactive
    get_response = await async_api_client.get(
        f"/api/v1/mentors/student-mentors/{relationship_id}",
        headers=mentor_data["headers"]
    )
    assert get_response.status_code == 200
    relationship_data = get_response.json()
    assert relationship_data["is_active"] is False
    
    # Verify that questions and homeworks are archived
    async with async_session() as session:
        # Check question is archived
        question_result = await session.execute(
            select(Question).where(Question.id == question.id)
        )
        archived_question = question_result.scalar_one_or_none()
        assert archived_question is not None
        assert archived_question.is_archived is True
        
        # Check homework is archived
        homework_result = await session.execute(
            select(Homework).where(Homework.id == homework.id)
        )
        archived_homework = homework_result.scalar_one_or_none()
        assert archived_homework is not None
        assert archived_homework.is_archived is True


@pytest.mark.asyncio
async def test_remove_student_from_mentor_as_student_fails(async_api_client: AsyncClient, test_user_pair):
    """Test that students cannot remove themselves from mentor's list"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    
    # First create a relationship
    create_response = await async_api_client.post(
        "/api/v1/mentors/student-mentors/",
        headers=mentor_data["headers"],
        json={
            "student_id": student_data["user"].id,
            "mentor_id": mentor_data["user"].id,
            "is_active": True,
            "notes": "Test relationship"
        }
    )
    assert create_response.status_code == 200
    relationship_id = create_response.json()["id"]
    
    # Try to remove student as student (should fail)
    response = await async_api_client.post(
        f"/api/v1/mentors/student-mentors/{relationship_id}/remove-student",
        headers=student_data["headers"]
    )
    assert response.status_code == 403
    assert "You can only remove students from your own mentor relationships" in response.json()["detail"]


@pytest.mark.asyncio
async def test_remove_student_from_mentor_already_inactive(async_api_client: AsyncClient, test_user_pair):
    """Test that removing already inactive relationship fails"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    
    # First create a relationship
    create_response = await async_api_client.post(
        "/api/v1/mentors/student-mentors/",
        headers=mentor_data["headers"],
        json={
            "student_id": student_data["user"].id,
            "mentor_id": mentor_data["user"].id,
            "is_active": False,  # Already inactive
            "notes": "Test inactive relationship"
        }
    )
    assert create_response.status_code == 200
    relationship_id = create_response.json()["id"]
    
    # Try to remove student from already inactive relationship (should fail)
    response = await async_api_client.post(
        f"/api/v1/mentors/student-mentors/{relationship_id}/remove-student",
        headers=mentor_data["headers"]
    )
    assert response.status_code == 400
    assert "Student-mentor relationship is already inactive" in response.json()["detail"]


@pytest.mark.asyncio
async def test_remove_student_from_other_mentor_relationship_fails(async_api_client: AsyncClient, test_user_pair, test_admin_user):
    """Test that a mentor cannot remove students from another mentor's relationship"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    admin_data = test_admin_user
    
    # First create a relationship between student and mentor
    create_response = await async_api_client.post(
        "/api/v1/mentors/student-mentors/",
        headers=mentor_data["headers"],
        json={
            "student_id": student_data["user"].id,
            "mentor_id": mentor_data["user"].id,
            "is_active": True,
            "notes": "Test relationship"
        }
    )
    assert create_response.status_code == 200
    relationship_id = create_response.json()["id"]
    
    # Try to remove student as admin (who is not the mentor in this relationship)
    response = await async_api_client.post(
        f"/api/v1/mentors/student-mentors/{relationship_id}/remove-student",
        headers=admin_data["headers"]
    )
    assert response.status_code == 403
    assert "You can only remove students from your own mentor relationships" in response.json()["detail"]