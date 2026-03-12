import pytest
import jwt
from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession
from httpx import AsyncClient

from server.book.models.homework import Homework
from server.book.enums.book_enums import HomeworkStatusEnum
from server.user.enums.user_enums import UserTypeEnum
from server.core.postgres.setup_db import async_session
from tests.conftest import generate_unique_email, generate_unique_phone, create_test_user_with_token
from server.user.services.jwt_auth_service import SettingsJWT


@pytest.mark.asyncio
async def test_create_homework_admin_or_mentor_only(async_api_client, test_admin_user):
    """Test that only admins and mentors can create homework"""
    # Use admin token from fixture
    headers = test_admin_user["headers"]
    
    # Create homework as admin
    homework_data = {
        "title": "Test Homework",
        "description": "Test description",
        "due_date": (datetime.now() + timedelta(days=7)).isoformat(),
        "status": HomeworkStatusEnum.assigned.value
    }
    
    response = await async_api_client.post(
        "/api/v1/homework/",
        headers=headers,
        json=homework_data
    )
    
    assert response.status_code == 200
    homework = response.json()
    assert homework["title"] == "Test Homework"
    assert homework["status"] == HomeworkStatusEnum.assigned.value


@pytest.mark.asyncio
async def test_create_homework_mentor_allowed(async_api_client, test_user_pair):
    """Test that mentors can create homework"""
    mentor_data = test_user_pair["mentor"]
    
    # Use mentor token from fixture
    headers = mentor_data["headers"]
    
    # Create homework as mentor
    homework_data = {
        "title": "Test Homework by Mentor",
        "description": "Test description from mentor",
        "status": HomeworkStatusEnum.assigned.value
    }
    
    response = await async_api_client.post(
        "/api/v1/homework/",
        headers=headers,
        json=homework_data
    )
    
    assert response.status_code == 200
    homework = response.json()
    assert homework["title"] == "Test Homework by Mentor"
    assert homework["status"] == HomeworkStatusEnum.assigned.value


@pytest.mark.asyncio
async def test_create_homework_student_forbidden(async_api_client, test_user_pair):
    """Test that students cannot create homework"""
    student_data = test_user_pair["student"]
    
    # Use student token from fixture
    headers = student_data["headers"]
    
    # Try to create homework as student
    homework_data = {
        "title": "Test Homework",
        "description": "Test description",
        "status": HomeworkStatusEnum.assigned.value
    }
    
    response = await async_api_client.post(
        "/api/v1/homework/",
        headers=headers,
        json=homework_data
    )
    
    assert response.status_code == 403
    assert "Admin or mentor privileges required" in response.json()["detail"]


@pytest.mark.asyncio
async def test_get_homeworks_list(async_api_client, test_admin_user):
    """Test getting homework list"""
    # Use admin token from fixture
    headers = test_admin_user["headers"]
    
    # Get homework list
    response = await async_api_client.get(
        "/api/v1/homework/",
        headers=headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert "page" in data


@pytest.mark.asyncio
async def test_get_my_homeworks_empty(async_api_client, test_user_pair):
    """Test getting user's homework when none exist"""
    student_data = test_user_pair["student"]
    
    # Use student token from fixture
    headers = student_data["headers"]
    
    # Get my homeworks
    response = await async_api_client.get(
        "/api/v1/homework/my/",
        headers=headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["items"] == []
    assert data["total"] == 0


@pytest.mark.asyncio
async def test_homework_status_enum_values():
    """Test that homework status enum has correct values"""
    assert HomeworkStatusEnum.assigned.value == "assigned"
    assert HomeworkStatusEnum.in_progress.value == "in_progress"
    assert HomeworkStatusEnum.submitted.value == "submitted"
    assert HomeworkStatusEnum.reviewed.value == "reviewed"
    assert HomeworkStatusEnum.completed.value == "completed"


@pytest.mark.asyncio
async def test_homework_model_creation(async_api_client):
    """Test homework model creation"""
    async with async_session() as session:
        homework = Homework(
            title="Test Homework",
            description="Test description",
            status=HomeworkStatusEnum.assigned
        )
        
        session.add(homework)
        await session.commit()
        await session.refresh(homework)
        
        assert homework.id is not None
        assert homework.title == "Test Homework"
        assert homework.status == HomeworkStatusEnum.assigned
        assert homework.created_at is not None


@pytest.mark.asyncio
async def test_homework_status_validation_valid_transitions(async_api_client, test_admin_user):
    """Test valid status transitions for homework"""
    headers = test_admin_user["headers"]
    
    # Create a homework first
    homework_data = {
        "title": "Test Homework for Status Validation",
        "description": "Test description",
        "status": HomeworkStatusEnum.assigned.value
    }
    
    create_response = await async_api_client.post(
        "/api/v1/homework/",
        headers=headers,
        json=homework_data
    )
    
    assert create_response.status_code == 200
    homework = create_response.json()
    homework_id = homework["id"]
    
    # Test valid transition: assigned -> submitted
    response = await async_api_client.patch(
        f"/api/v1/homework/{homework_id}/status",
        headers=headers,
        json={"status": HomeworkStatusEnum.submitted.value}
    )
    
    assert response.status_code == 200
    updated_homework = response.json()
    assert updated_homework["status"] == HomeworkStatusEnum.submitted.value
    
    # Test valid transition: submitted -> in_progress
    response = await async_api_client.patch(
        f"/api/v1/homework/{homework_id}/status",
        headers=headers,
        json={"status": HomeworkStatusEnum.in_progress.value}
    )
    
    assert response.status_code == 200
    updated_homework = response.json()
    assert updated_homework["status"] == HomeworkStatusEnum.in_progress.value
    
    # Test valid transition: in_progress -> completed
    response = await async_api_client.patch(
        f"/api/v1/homework/{homework_id}/status",
        headers=headers,
        json={"status": HomeworkStatusEnum.completed.value}
    )
    
    assert response.status_code == 200
    updated_homework = response.json()
    assert updated_homework["status"] == HomeworkStatusEnum.completed.value


@pytest.mark.asyncio
async def test_homework_status_validation_invalid_transitions(async_api_client, test_admin_user):
    """Test invalid status transitions for homework"""
    headers = test_admin_user["headers"]
    
    # Create a homework first
    homework_data = {
        "title": "Test Homework for Invalid Status Validation",
        "description": "Test description",
        "status": HomeworkStatusEnum.assigned.value
    }
    
    create_response = await async_api_client.post(
        "/api/v1/homework/",
        headers=headers,
        json=homework_data
    )
    
    assert create_response.status_code == 200
    homework = create_response.json()
    homework_id = homework["id"]
    
    # Test invalid transition: assigned -> completed (should fail)
    response = await async_api_client.patch(
        f"/api/v1/homework/{homework_id}/status",
        headers=headers,
        json={"status": HomeworkStatusEnum.completed.value}
    )
    
    assert response.status_code == 400
    error_detail = response.json()["detail"]
    assert error_detail["error"] == "invalid_status_transition"
    assert error_detail["current_status"] == "assigned"
    assert error_detail["attempted_status"] == "completed"
    assert "submitted" in error_detail["allowed_transitions"]
    assert len(error_detail["allowed_transitions"]) == 1
    
    # Test invalid transition: assigned -> in_progress (should fail)
    response = await async_api_client.patch(
        f"/api/v1/homework/{homework_id}/status",
        headers=headers,
        json={"status": HomeworkStatusEnum.in_progress.value}
    )
    
    assert response.status_code == 400
    error_detail = response.json()["detail"]
    assert error_detail["error"] == "invalid_status_transition"
    assert error_detail["current_status"] == "assigned"
    assert error_detail["attempted_status"] == "in_progress"
    assert "submitted" in error_detail["allowed_transitions"]
    assert len(error_detail["allowed_transitions"]) == 1


@pytest.mark.asyncio
async def test_homework_status_validation_completed_final_state(async_api_client, test_admin_user):
    """Test that completed status is final and allows no further transitions"""
    headers = test_admin_user["headers"]
    
    # Create a homework and transition it to completed
    homework_data = {
        "title": "Test Homework for Final State",
        "description": "Test description",
        "status": HomeworkStatusEnum.assigned.value
    }
    
    create_response = await async_api_client.post(
        "/api/v1/homework/",
        headers=headers,
        json=homework_data
    )
    
    assert create_response.status_code == 200
    homework = create_response.json()
    homework_id = homework["id"]
    
    # Transition to submitted
    response = await async_api_client.patch(
        f"/api/v1/homework/{homework_id}/status",
        headers=headers,
        json={"status": HomeworkStatusEnum.submitted.value}
    )
    assert response.status_code == 200
    
    # Transition to completed
    response = await async_api_client.patch(
        f"/api/v1/homework/{homework_id}/status",
        headers=headers,
        json={"status": HomeworkStatusEnum.completed.value}
    )
    assert response.status_code == 200
    
    # Try to transition from completed to any other status (should all fail)
    for status in [HomeworkStatusEnum.assigned, HomeworkStatusEnum.submitted, HomeworkStatusEnum.in_progress, HomeworkStatusEnum.reviewed]:
        response = await async_api_client.patch(
            f"/api/v1/homework/{homework_id}/status",
            headers=headers,
            json={"status": status.value}
        )
        
        assert response.status_code == 400
        error_detail = response.json()["detail"]
        assert error_detail["error"] == "invalid_status_transition"
        assert error_detail["current_status"] == "completed"
        assert error_detail["attempted_status"] == status.name
        assert len(error_detail["allowed_transitions"]) == 0


@pytest.mark.asyncio
async def test_student_can_only_submit_homework(async_api_client, test_user_pair):
    """Test that students can only mark homework as submitted from assigned and in_progress"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    
    # Create homework as mentor for the student
    mentor_headers = mentor_data["headers"]
    homework_data = {
        "title": "Test Homework for Student",
        "description": "Test description for student",
        "status": HomeworkStatusEnum.assigned.value,
        "student_id": student_data["user"].id  # Assign to the student
    }
    
    create_response = await async_api_client.post(
        "/api/v1/homework/",
        headers=mentor_headers,
        json=homework_data
    )
    
    assert create_response.status_code == 200
    homework = create_response.json()
    homework_id = homework["id"]
    
    # Debug: print homework details
    print(f"Created homework: {homework}")
    print(f"Student ID in homework: {homework.get('student_id')}")
    print(f"Student ID from fixture: {student_data['user'].id}")
    
    # Verify notification was created for the student
    student_headers = student_data["headers"]
    notifications_response = await async_api_client.get(
        "/api/v1/notifications/",
        headers=student_headers
    )
    assert notifications_response.status_code == 200
    notifications = notifications_response.json()
    assert "items" in notifications or isinstance(notifications, list)
    
    # Handle pagination response format
    if "items" in notifications:
        notifications_list = notifications["items"]
    else:
        notifications_list = notifications
    
    # Find notification related to this homework
    homework_notification = None
    for notification in notifications_list:
        if notification.get("homework_id") == homework_id:
            homework_notification = notification
            break
    
    assert homework_notification is not None, "Notification for homework should be created"
    assert homework_notification["title"] == "New Homework assigned"
    assert "Test Homework for Student" in homework_notification["message"]
    assert homework_notification["homework_id"] == homework_id
    assert homework_notification["is_read"] is False
    
    # Student should be able to update status to submitted from assigned
    response = await async_api_client.patch(
        f"/api/v1/homework/{homework_id}/status",
        headers=student_headers,
        json={"status": HomeworkStatusEnum.submitted.value}
    )
    
    assert response.status_code == 200
    updated_homework = response.json()
    assert updated_homework["status"] == HomeworkStatusEnum.submitted.value
    
    # Mentor should be able to change status to in_progress
    response = await async_api_client.patch(
        f"/api/v1/homework/{homework_id}/status",
        headers=mentor_headers,
        json={"status": HomeworkStatusEnum.in_progress.value}
    )
    
    assert response.status_code == 200
    updated_homework = response.json()
    assert updated_homework["status"] == HomeworkStatusEnum.in_progress.value
    
    # Student should be able to update status to submitted from in_progress
    response = await async_api_client.patch(
        f"/api/v1/homework/{homework_id}/status",
        headers=student_headers,
        json={"status": HomeworkStatusEnum.submitted.value}
    )
    
    assert response.status_code == 200
    updated_homework = response.json()
    assert updated_homework["status"] == HomeworkStatusEnum.submitted.value
    
    # Student should NOT be able to update status to in_progress from submitted
    response = await async_api_client.patch(
        f"/api/v1/homework/{homework_id}/status",
        headers=student_headers,
        json={"status": HomeworkStatusEnum.in_progress.value}
    )
    
    assert response.status_code == 400
    error_detail = response.json()["detail"]
    assert error_detail["error"] == "invalid_status_transition"
    assert error_detail["current_status"] == "submitted"
    assert error_detail["attempted_status"] == "in_progress"
    assert len(error_detail["allowed_transitions"]) == 0
    
    # Student should NOT be able to update status to completed from submitted
    response = await async_api_client.patch(
        f"/api/v1/homework/{homework_id}/status",
        headers=student_headers,
        json={"status": HomeworkStatusEnum.completed.value}
    )
    
    assert response.status_code == 400
    error_detail = response.json()["detail"]
    assert error_detail["error"] == "invalid_status_transition"
    assert error_detail["current_status"] == "submitted"
    assert error_detail["attempted_status"] == "completed"
    assert len(error_detail["allowed_transitions"]) == 0


@pytest.mark.asyncio
async def test_student_cannot_update_other_student_homework(async_api_client, test_user_pair):
    """Test that students cannot update homework assigned to other students"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    
    # Create homework as mentor for a different student (using mentor as student_id for simplicity)
    mentor_headers = mentor_data["headers"]
    homework_data = {
        "title": "Test Homework for Other Student",
        "description": "Test description",
        "status": HomeworkStatusEnum.assigned.value,
        "student_id": mentor_data["user"].id  # Assign to mentor instead of student
    }
    
    create_response = await async_api_client.post(
        "/api/v1/homework/",
        headers=mentor_headers,
        json=homework_data
    )
    
    assert create_response.status_code == 200
    homework = create_response.json()
    homework_id = homework["id"]
    
    # Student should not be able to update homework assigned to someone else
    student_headers = student_data["headers"]
    response = await async_api_client.patch(
        f"/api/v1/homework/{homework_id}/status",
        headers=student_headers,
        json={"status": HomeworkStatusEnum.submitted.value}
    )
    
    assert response.status_code == 403
    assert "Access denied" in response.json()["detail"]


@pytest.mark.asyncio
async def test_mentor_can_do_all_transitions(async_api_client, test_user_pair):
    """Test that mentors can perform all status transitions"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    
    # Create homework as mentor for the student
    mentor_headers = mentor_data["headers"]
    homework_data = {
        "title": "Test Homework for Mentor Transitions",
        "description": "Test description",
        "status": HomeworkStatusEnum.assigned.value,
        "student_id": student_data["user"].id  # Assign to the student
    }
    
    create_response = await async_api_client.post(
        "/api/v1/homework/",
        headers=mentor_headers,
        json=homework_data
    )
    
    assert create_response.status_code == 200
    homework = create_response.json()
    homework_id = homework["id"]
    
    # Mentor should be able to transition to submitted
    response = await async_api_client.patch(
        f"/api/v1/homework/{homework_id}/status",
        headers=mentor_headers,
        json={"status": HomeworkStatusEnum.submitted.value}
    )
    assert response.status_code == 200
    
    # Mentor should be able to transition to in_progress
    response = await async_api_client.patch(
        f"/api/v1/homework/{homework_id}/status",
        headers=mentor_headers,
        json={"status": HomeworkStatusEnum.in_progress.value}
    )
    assert response.status_code == 200
    
    # Mentor should be able to transition to completed
    response = await async_api_client.patch(
        f"/api/v1/homework/{homework_id}/status",
        headers=mentor_headers,
        json={"status": HomeworkStatusEnum.completed.value}
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_debug_homework_creation(async_api_client, test_user_pair):
    """Debug test to check homework creation and student_id assignment"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    
    # Create homework as mentor for the student
    mentor_headers = mentor_data["headers"]
    homework_data = {
        "title": "Debug Homework",
        "description": "Debug description",
        "status": HomeworkStatusEnum.assigned.value,
        "student_id": student_data["user"].id
    }
    
    print(f"Creating homework with data: {homework_data}")
    print(f"Student ID from fixture: {student_data['user'].id}")
    
    create_response = await async_api_client.post(
        "/api/v1/homework/",
        headers=mentor_headers,
        json=homework_data
    )
    
    print(f"Create response status: {create_response.status_code}")
    if create_response.status_code == 200:
        homework = create_response.json()
        print(f"Created homework: {homework}")
        print(f"Homework student_id: {homework.get('student_id')}")
        print(f"Homework mentor_id: {homework.get('mentor_id')}")
    else:
        print(f"Create response error: {create_response.text}")
    
    assert create_response.status_code == 200


@pytest.mark.asyncio
async def test_completed_at_field_set_on_status_change(async_api_client, test_admin_user):
    """Test that completed_at field is automatically set when status changes to completed"""
    headers = test_admin_user["headers"]
    
    # Create homework
    homework_data = {
        "title": "Test Homework for Completion",
        "description": "Test description",
        "status": HomeworkStatusEnum.assigned.value
    }
    
    create_response = await async_api_client.post(
        "/api/v1/homework/",
        headers=headers,
        json=homework_data
    )
    
    assert create_response.status_code == 200
    homework = create_response.json()
    homework_id = homework["id"]
    
    # Initially completed_at should be None
    assert homework["completed_at"] is None
    
    # First transition: assigned -> submitted (valid transition)
    response = await async_api_client.patch(
        f"/api/v1/homework/{homework_id}/status",
        headers=headers,
        json={"status": HomeworkStatusEnum.submitted.value}
    )
    
    assert response.status_code == 200
    updated_homework = response.json()
    assert updated_homework["status"] == HomeworkStatusEnum.submitted.value
    assert updated_homework["completed_at"] is None  # Still None
    
    # Second transition: submitted -> completed (valid transition)
    response = await async_api_client.patch(
        f"/api/v1/homework/{homework_id}/status",
        headers=headers,
        json={"status": HomeworkStatusEnum.completed.value}
    )
    
    assert response.status_code == 200
    updated_homework = response.json()
    
    # completed_at should now be set
    assert updated_homework["status"] == HomeworkStatusEnum.completed.value
    assert updated_homework["completed_at"] is not None
    
    # Verify the date is recent (within last minute)
    from datetime import datetime, timezone
    completed_at = datetime.fromisoformat(updated_homework["completed_at"].replace('Z', '+00:00'))
    now = datetime.now(timezone.utc)
    # Convert completed_at to UTC timezone-aware datetime for comparison
    completed_at_utc = completed_at.replace(tzinfo=timezone.utc)
    time_diff = abs((now - completed_at_utc).total_seconds())
    assert time_diff < 60  # Should be within last minute


@pytest.mark.asyncio
async def test_completed_at_not_set_on_other_status_changes(async_api_client, test_admin_user):
    """Test that completed_at field is not set when changing to non-completed status"""
    headers = test_admin_user["headers"]
    
    # Create homework
    homework_data = {
        "title": "Test Homework for Status Changes",
        "description": "Test description",
        "status": HomeworkStatusEnum.assigned.value
    }
    
    create_response = await async_api_client.post(
        "/api/v1/homework/",
        headers=headers,
        json=homework_data
    )
    
    assert create_response.status_code == 200
    homework = create_response.json()
    homework_id = homework["id"]
    
    # Change status to submitted (not completed)
    response = await async_api_client.patch(
        f"/api/v1/homework/{homework_id}/status",
        headers=headers,
        json={"status": HomeworkStatusEnum.submitted.value}
    )
    
    assert response.status_code == 200
    updated_homework = response.json()
    
    # completed_at should still be None
    assert updated_homework["status"] == HomeworkStatusEnum.submitted.value
    assert updated_homework["completed_at"] is None


@pytest.mark.asyncio
async def test_completed_at_set_multiple_times(async_api_client, test_admin_user):
    """Test that completed_at field is set each time when transitioning to completed status"""
    headers = test_admin_user["headers"]
    
    # Create homework
    homework_data = {
        "title": "Test Homework Multiple Completions",
        "description": "Test description",
        "status": HomeworkStatusEnum.assigned.value
    }
    
    create_response = await async_api_client.post(
        "/api/v1/homework/",
        headers=headers,
        json=homework_data
    )
    
    assert create_response.status_code == 200
    homework = create_response.json()
    homework_id = homework["id"]
    
    # First transition: assigned -> submitted -> completed
    response = await async_api_client.patch(
        f"/api/v1/homework/{homework_id}/status",
        headers=headers,
        json={"status": HomeworkStatusEnum.submitted.value}
    )
    
    assert response.status_code == 200
    
    response = await async_api_client.patch(
        f"/api/v1/homework/{homework_id}/status",
        headers=headers,
        json={"status": HomeworkStatusEnum.completed.value}
    )
    
    assert response.status_code == 200
    first_completed = response.json()
    assert first_completed["status"] == HomeworkStatusEnum.completed.value
    assert first_completed["completed_at"] is not None
    first_completed_at = first_completed["completed_at"]
    
    # Wait a moment to ensure time difference
    import asyncio
    await asyncio.sleep(1)
    
    # Since completed is a final state, we can't transition away from it
    # But we can test that completed_at is set correctly
    # Let's create another homework to test the logic again
    homework_data2 = {
        "title": "Test Homework Second Completion",
        "description": "Test description",
        "status": HomeworkStatusEnum.assigned.value
    }
    
    create_response2 = await async_api_client.post(
        "/api/v1/homework/",
        headers=headers,
        json=homework_data2
    )
    
    assert create_response2.status_code == 200
    homework2 = create_response2.json()
    homework_id2 = homework2["id"]
    
    # Direct transition: assigned -> submitted -> completed
    response = await async_api_client.patch(
        f"/api/v1/homework/{homework_id2}/status",
        headers=headers,
        json={"status": HomeworkStatusEnum.submitted.value}
    )
    
    assert response.status_code == 200
    
    response = await async_api_client.patch(
        f"/api/v1/homework/{homework_id2}/status",
        headers=headers,
        json={"status": HomeworkStatusEnum.completed.value}
    )
    
    assert response.status_code == 200
    second_completed = response.json()
    assert second_completed["status"] == HomeworkStatusEnum.completed.value
    assert second_completed["completed_at"] is not None
    second_completed_at = second_completed["completed_at"]
    
    # The two completion times should be different
    assert first_completed_at != second_completed_at


@pytest.mark.asyncio
async def test_mentor_can_see_both_mentor_and_student_homeworks(async_api_client, test_user_pair):
    """Test that mentors can see both homework they assigned and homework assigned to them"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    
    # Create a second mentor to assign homework to the first mentor
    async with async_session() as session:
        second_mentor_email = generate_unique_email("second_mentor")
        second_mentor_phone = generate_unique_phone()
        second_mentor, second_mentor_token = await create_test_user_with_token(
            session, second_mentor_email, second_mentor_phone, UserTypeEnum.mentor, "Second", "Mentor"
        )
        second_mentor_headers = {"Authorization": f"Bearer {second_mentor_token}"}
    
    # Create homework as first mentor for student
    mentor_headers = mentor_data["headers"]
    homework_data_1 = {
        "title": "Homework created by first mentor",
        "description": "Test description",
        "status": HomeworkStatusEnum.assigned.value,
        "student_id": student_data["user"].id
    }
    
    create_response_1 = await async_api_client.post(
        "/api/v1/homework/",
        headers=mentor_headers,
        json=homework_data_1
    )
    
    assert create_response_1.status_code == 200
    homework_1 = create_response_1.json()
    
    # Create homework as second mentor for first mentor (first mentor as student)
    homework_data_2 = {
        "title": "Homework assigned to first mentor",
        "description": "Test description",
        "status": HomeworkStatusEnum.assigned.value,
        "student_id": mentor_data["user"].id
    }
    
    create_response_2 = await async_api_client.post(
        "/api/v1/homework/",
        headers=second_mentor_headers,
        json=homework_data_2
    )
    
    assert create_response_2.status_code == 200
    homework_2 = create_response_2.json()
    
    # First mentor should see both homeworks
    response = await async_api_client.get(
        "/api/v1/homework/my/",
        headers=mentor_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    
    # Should have 2 homeworks total
    assert data["total"] == 2
    
    # Check that both homeworks are present
    homework_ids = [hw["id"] for hw in data["items"]]
    assert homework_1["id"] in homework_ids
    assert homework_2["id"] in homework_ids
    
    # Verify the roles are correct
    for hw in data["items"]:
        if hw["id"] == homework_1["id"]:
            # First mentor is the mentor for this homework
            assert hw["mentor_id"] == mentor_data["user"].id
            assert hw["student_id"] == student_data["user"].id
        elif hw["id"] == homework_2["id"]:
            # First mentor is the student for this homework
            assert hw["mentor_id"] == second_mentor.id
            assert hw["student_id"] == mentor_data["user"].id


@pytest.mark.asyncio
async def test_homework_filter_by_is_archived(async_api_client: AsyncClient, admin_token, test_books):
    """Test filtering homework by is_archived field"""
    # Create test data
    book_id = test_books[0]["id"]
    
    # Get admin user ID from token
    jwt_settings = SettingsJWT()
    token_payload = jwt.decode(admin_token, jwt_settings.JWT_SECRET_KEY, algorithms=[jwt_settings.JWT_ALGORITHM])
    admin_user_id = token_payload["user_id"]
    
    async with async_session() as session:
        # Create non-archived homework
        homework1 = Homework(
            title="Test Homework Not Archived",
            description="Test homework description",
            book_id=book_id,
            student_id=admin_user_id,  # Use admin as student for testing
            mentor_id=admin_user_id,   # Use admin as mentor for testing
            status=HomeworkStatusEnum.assigned,
            is_archived=False
        )
        session.add(homework1)
        
        # Create archived homework
        homework2 = Homework(
            title="Test Homework Archived",
            description="Test archived homework description",
            book_id=book_id,
            student_id=admin_user_id,  # Use admin as student for testing
            mentor_id=admin_user_id,   # Use admin as mentor for testing
            status=HomeworkStatusEnum.completed,
            is_archived=True
        )
        session.add(homework2)
        
        await session.commit()
        await session.refresh(homework1)
        await session.refresh(homework2)
    
    # Test filtering by is_archived=False
    response = await async_api_client.get(
        "/api/v1/homework/?is_archived=false",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    homeworks_data = response.json()
    homeworks = homeworks_data["items"]
    
    # Should find the non-archived homework
    non_archived_homeworks = [h for h in homeworks if h["title"] == "Test Homework Not Archived"]
    assert len(non_archived_homeworks) >= 1
    
    # Test filtering by is_archived=True
    response = await async_api_client.get(
        "/api/v1/homework/?is_archived=true",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    homeworks_data = response.json()
    homeworks = homeworks_data["items"]
    
    # Should find the archived homework
    archived_homeworks = [h for h in homeworks if h["title"] == "Test Homework Archived"]
    assert len(archived_homeworks) >= 1
    
    # Test without filter (should return both)
    response = await async_api_client.get(
        "/api/v1/homework/",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    homeworks_data = response.json()
    homeworks = homeworks_data["items"]
    
    # Should find both homeworks
    both_homeworks = [h for h in homeworks if "Test Homework" in h["title"]]
    assert len(both_homeworks) >= 2


@pytest.mark.asyncio
async def test_homework_archived_sorting_order(async_api_client: AsyncClient, admin_token, test_books):
    """Test that archived homeworks are always sorted to the end regardless of other sorting criteria"""
    # Create test data
    book_id = test_books[0]["id"]
    
    # Get admin user ID from token
    jwt_settings = SettingsJWT()
    token_payload = jwt.decode(admin_token, jwt_settings.JWT_SECRET_KEY, algorithms=[jwt_settings.JWT_ALGORITHM])
    admin_user_id = token_payload["user_id"]
    
    async with async_session() as session:
        # Create archived homework with newer date
        archived_homework = Homework(
            title="A Archived Homework",
            description="Archived homework description",
            book_id=book_id,
            student_id=admin_user_id,
            mentor_id=admin_user_id,
            status=HomeworkStatusEnum.assigned,
            is_archived=True,
            created_at=datetime.now()  # Use naive datetime
        )
        session.add(archived_homework)
        
        # Create non-archived homework with older date
        non_archived_homework = Homework(
            title="Z Non-Archived Homework",
            description="Non-archived homework description",
            book_id=book_id,
            student_id=admin_user_id,
            mentor_id=admin_user_id,
            status=HomeworkStatusEnum.assigned,
            is_archived=False,
            created_at=datetime.now() - timedelta(hours=1)  # Use naive datetime
        )
        session.add(non_archived_homework)
        
        await session.commit()
        await session.refresh(archived_homework)
        await session.refresh(non_archived_homework)
    
    # Test sorting by created_at desc (newest first) - archived should still be at the end
    response = await async_api_client.get(
        "/api/v1/homework/?sort_by=created_at&sort_order=desc",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    homeworks_data = response.json()
    homeworks = homeworks_data["items"]
    
    # Find our test homeworks
    test_homeworks = [h for h in homeworks if "Test Homework" in h["title"] or "Archived Homework" in h["title"] or "Non-Archived Homework" in h["title"]]
    assert len(test_homeworks) >= 2
    
    # Find our specific homeworks
    archived_found = None
    non_archived_found = None
    for hw in test_homeworks:
        if hw["title"] == "A Archived Homework":
            archived_found = hw
        elif hw["title"] == "Z Non-Archived Homework":
            non_archived_found = hw
    
    assert archived_found is not None
    assert non_archived_found is not None
    
    # Archived homework should come after non-archived homework
    archived_index = test_homeworks.index(archived_found)
    non_archived_index = test_homeworks.index(non_archived_found)
    assert archived_index > non_archived_index, "Archived homework should be sorted to the end"
    
    # Test sorting by title asc - archived should still be at the end
    response = await async_api_client.get(
        "/api/v1/homework/?sort_by=title&sort_order=asc",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    homeworks_data = response.json()
    homeworks = homeworks_data["items"]
    
    # Find our test homeworks again
    test_homeworks = [h for h in homeworks if "Test Homework" in h["title"] or "Archived Homework" in h["title"] or "Non-Archived Homework" in h["title"]]
    
    # Find our specific homeworks
    archived_found = None
    non_archived_found = None
    for hw in test_homeworks:
        if hw["title"] == "A Archived Homework":
            archived_found = hw
        elif hw["title"] == "Z Non-Archived Homework":
            non_archived_found = hw
    
    assert archived_found is not None
    assert non_archived_found is not None
    
    # Even though "A" comes before "Z" alphabetically, archived should still be at the end
    archived_index = test_homeworks.index(archived_found)
    non_archived_index = test_homeworks.index(non_archived_found)
    assert archived_index > non_archived_index, "Archived homework should be sorted to the end even when sorting by title"


@pytest.mark.asyncio
async def test_homework_filter_by_multiple_statuses(async_api_client: AsyncClient, admin_token, test_books):
    """Test filtering homework by multiple statuses simultaneously"""
    # Create test data
    book_id = test_books[0]["id"]
    
    # Get admin user ID from token
    jwt_settings = SettingsJWT()
    token_payload = jwt.decode(admin_token, jwt_settings.JWT_SECRET_KEY, algorithms=[jwt_settings.JWT_ALGORITHM])
    admin_user_id = token_payload["user_id"]
    
    async with async_session() as session:
        # Create homework with different statuses
        homework1 = Homework(
            title="Assigned Homework",
            description="Assigned homework description",
            book_id=book_id,
            student_id=admin_user_id,
            mentor_id=admin_user_id,
            status=HomeworkStatusEnum.assigned,
            is_archived=False
        )
        session.add(homework1)
        
        homework2 = Homework(
            title="In Progress Homework",
            description="In progress homework description",
            book_id=book_id,
            student_id=admin_user_id,
            mentor_id=admin_user_id,
            status=HomeworkStatusEnum.in_progress,
            is_archived=False
        )
        session.add(homework2)
        
        homework3 = Homework(
            title="Completed Homework",
            description="Completed homework description",
            book_id=book_id,
            student_id=admin_user_id,
            mentor_id=admin_user_id,
            status=HomeworkStatusEnum.completed,
            is_archived=False
        )
        session.add(homework3)
        
        homework4 = Homework(
            title="Submitted Homework",
            description="Submitted homework description",
            book_id=book_id,
            student_id=admin_user_id,
            mentor_id=admin_user_id,
            status=HomeworkStatusEnum.submitted,
            is_archived=False
        )
        session.add(homework4)
        
        await session.commit()
        await session.refresh(homework1)
        await session.refresh(homework2)
        await session.refresh(homework3)
        await session.refresh(homework4)
    
    # Test filtering by single status
    response = await async_api_client.get(
        "/api/v1/homework/?status=assigned",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    homeworks_data = response.json()
    homeworks = homeworks_data["items"]
    
    # Should find only assigned homework
    assigned_homeworks = [h for h in homeworks if h["title"] == "Assigned Homework"]
    assert len(assigned_homeworks) >= 1
    
    # Test filtering by multiple statuses using comma-separated values
    response = await async_api_client.get(
        "/api/v1/homework/?status=assigned,in_progress",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    homeworks_data = response.json()
    homeworks = homeworks_data["items"]
    
    # Should find both assigned and in_progress homeworks
    test_homeworks = [h for h in homeworks if h["title"] in ["Assigned Homework", "In Progress Homework"]]
    assert len(test_homeworks) >= 2
    
    # Verify statuses
    statuses = [h["status"] for h in test_homeworks]
    assert "assigned" in statuses
    assert "in_progress" in statuses
    assert "completed" not in statuses
    assert "submitted" not in statuses
    
    # Test filtering by three statuses using comma-separated values
    response = await async_api_client.get(
        "/api/v1/homework/?status=assigned,in_progress,submitted",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    homeworks_data = response.json()
    homeworks = homeworks_data["items"]
    
    # Should find assigned, in_progress, and submitted homeworks
    test_homeworks = [h for h in homeworks if h["title"] in ["Assigned Homework", "In Progress Homework", "Submitted Homework"]]
    assert len(test_homeworks) >= 3
    
    # Verify statuses
    statuses = [h["status"] for h in test_homeworks]
    assert "assigned" in statuses
    assert "in_progress" in statuses
    assert "submitted" in statuses
    assert "completed" not in statuses


@pytest.mark.asyncio
async def test_homework_filter_by_status_list_in_json(async_api_client: AsyncClient, admin_token, test_books):
    """Test filtering homework by status list in JSON request body"""
    # Create test data
    book_id = test_books[0]["id"]
    
    # Get admin user ID from token
    jwt_settings = SettingsJWT()
    token_payload = jwt.decode(admin_token, jwt_settings.JWT_SECRET_KEY, algorithms=[jwt_settings.JWT_ALGORITHM])
    admin_user_id = token_payload["user_id"]
    
    async with async_session() as session:
        # Create homework with different statuses
        homework1 = Homework(
            title="Assigned Homework JSON",
            description="Assigned homework description",
            book_id=book_id,
            student_id=admin_user_id,
            mentor_id=admin_user_id,
            status=HomeworkStatusEnum.assigned,
            is_archived=False
        )
        session.add(homework1)
        
        homework2 = Homework(
            title="In Progress Homework JSON",
            description="In progress homework description",
            book_id=book_id,
            student_id=admin_user_id,
            mentor_id=admin_user_id,
            status=HomeworkStatusEnum.in_progress,
            is_archived=False
        )
        session.add(homework2)
        
        homework3 = Homework(
            title="Completed Homework JSON",
            description="Completed homework description",
            book_id=book_id,
            student_id=admin_user_id,
            mentor_id=admin_user_id,
            status=HomeworkStatusEnum.completed,
            is_archived=False
        )
        session.add(homework3)
        
        homework4 = Homework(
            title="Submitted Homework JSON",
            description="Submitted homework description",
            book_id=book_id,
            student_id=admin_user_id,
            mentor_id=admin_user_id,
            status=HomeworkStatusEnum.submitted,
            is_archived=False
        )
        session.add(homework4)
        
        await session.commit()
        await session.refresh(homework1)
        await session.refresh(homework2)
        await session.refresh(homework3)
        await session.refresh(homework4)
    
    # Test filtering by status list using POST request with JSON body
    # Note: This would require a POST endpoint that accepts filtering criteria
    # For now, we'll test the service method directly
    
    from server.book.services.homework_service import HomeworkService
    
    async with async_session() as session:
        homework_service = HomeworkService()
        
        # Test filtering by single status
        homeworks = await homework_service.get_multi(
            db=session,
            student_id=admin_user_id,
            mentor_id=admin_user_id,
            book_id=book_id,
            status=HomeworkStatusEnum.assigned,
            is_archived=False
        )
        
        # Should find only assigned homework
        assigned_homeworks = [h for h in homeworks if h.title == "Assigned Homework JSON"]
        assert len(assigned_homeworks) == 1
        assert assigned_homeworks[0].status == HomeworkStatusEnum.assigned
        
        # Test filtering by multiple statuses as list
        homeworks = await homework_service.get_multi(
            db=session,
            student_id=admin_user_id,
            mentor_id=admin_user_id,
            book_id=book_id,
            status=[HomeworkStatusEnum.assigned, HomeworkStatusEnum.in_progress],
            is_archived=False
        )
        
        # Should find both assigned and in_progress homeworks
        test_homeworks = [h for h in homeworks if h.title in ["Assigned Homework JSON", "In Progress Homework JSON"]]
        assert len(test_homeworks) == 2
        
        # Verify statuses
        statuses = [h.status for h in test_homeworks]
        assert HomeworkStatusEnum.assigned in statuses
        assert HomeworkStatusEnum.in_progress in statuses
        assert HomeworkStatusEnum.completed not in statuses
        assert HomeworkStatusEnum.submitted not in statuses
        
        # Test filtering by three statuses as list
        homeworks = await homework_service.get_multi(
            db=session,
            student_id=admin_user_id,
            mentor_id=admin_user_id,
            book_id=book_id,
            status=[HomeworkStatusEnum.assigned, HomeworkStatusEnum.in_progress, HomeworkStatusEnum.submitted],
            is_archived=False
        )
        
        # Should find assigned, in_progress, and submitted homeworks
        test_homeworks = [h for h in homeworks if h.title in ["Assigned Homework JSON", "In Progress Homework JSON", "Submitted Homework JSON"]]
        assert len(test_homeworks) == 3
        
        # Verify statuses
        statuses = [h.status for h in test_homeworks]
        assert HomeworkStatusEnum.assigned in statuses
        assert HomeworkStatusEnum.in_progress in statuses
        assert HomeworkStatusEnum.submitted in statuses
        assert HomeworkStatusEnum.completed not in statuses


@pytest.mark.asyncio
async def test_homework_filter_by_status_array_query_param(async_api_client: AsyncClient, admin_token, test_books):
    """Test filtering homework by status array using query parameters with multiple values"""
    # Create test data
    book_id = test_books[0]["id"]
    
    # Get admin user ID from token
    jwt_settings = SettingsJWT()
    token_payload = jwt.decode(admin_token, jwt_settings.JWT_SECRET_KEY, algorithms=[jwt_settings.JWT_ALGORITHM])
    admin_user_id = token_payload["user_id"]
    
    async with async_session() as session:
        # Create homework with different statuses
        homework1 = Homework(
            title="Assigned Homework Array",
            description="Assigned homework description",
            book_id=book_id,
            student_id=admin_user_id,
            mentor_id=admin_user_id,
            status=HomeworkStatusEnum.assigned,
            is_archived=False
        )
        session.add(homework1)
        
        homework2 = Homework(
            title="In Progress Homework Array",
            description="In progress homework description",
            book_id=book_id,
            student_id=admin_user_id,
            mentor_id=admin_user_id,
            status=HomeworkStatusEnum.in_progress,
            is_archived=False
        )
        session.add(homework2)
        
        homework3 = Homework(
            title="Completed Homework Array",
            description="Completed homework description",
            book_id=book_id,
            student_id=admin_user_id,
            mentor_id=admin_user_id,
            status=HomeworkStatusEnum.completed,
            is_archived=False
        )
        session.add(homework3)
        
        await session.commit()
        await session.refresh(homework1)
        await session.refresh(homework2)
        await session.refresh(homework3)
    
    # Test filtering by multiple statuses using comma-separated values
    response = await async_api_client.get(
        "/api/v1/homework/?status=assigned,in_progress",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    homeworks_data = response.json()
    homeworks = homeworks_data["items"]
    
    # Should find both assigned and in_progress homeworks
    test_homeworks = [h for h in homeworks if h["title"] in ["Assigned Homework Array", "In Progress Homework Array"]]
    assert len(test_homeworks) >= 2
    
    # Verify statuses
    statuses = [h["status"] for h in test_homeworks]
    assert "assigned" in statuses
    assert "in_progress" in statuses
    assert "completed" not in statuses


@pytest.mark.asyncio
async def test_my_homework_filter_by_multiple_statuses(async_api_client: AsyncClient, admin_token, test_books):
    """Test filtering my homework by multiple statuses using comma-separated values"""
    # Create test data
    book_id = test_books[0]["id"]
    
    # Get admin user ID from token
    jwt_settings = SettingsJWT()
    token_payload = jwt.decode(admin_token, jwt_settings.JWT_SECRET_KEY, algorithms=[jwt_settings.JWT_ALGORITHM])
    admin_user_id = token_payload["user_id"]
    
    async with async_session() as session:
        # Create homework with different statuses
        homework1 = Homework(
            title="My Assigned Homework",
            description="My assigned homework description",
            book_id=book_id,
            student_id=admin_user_id,
            mentor_id=admin_user_id,
            status=HomeworkStatusEnum.assigned,
            is_archived=False
        )
        session.add(homework1)
        
        homework2 = Homework(
            title="My In Progress Homework",
            description="My in progress homework description",
            book_id=book_id,
            student_id=admin_user_id,
            mentor_id=admin_user_id,
            status=HomeworkStatusEnum.in_progress,
            is_archived=False
        )
        session.add(homework2)
        
        homework3 = Homework(
            title="My Completed Homework",
            description="My completed homework description",
            book_id=book_id,
            student_id=admin_user_id,
            mentor_id=admin_user_id,
            status=HomeworkStatusEnum.completed,
            is_archived=False
        )
        session.add(homework3)
        
        await session.commit()
        await session.refresh(homework1)
        await session.refresh(homework2)
        await session.refresh(homework3)
    
    # Test filtering by single status
    response = await async_api_client.get(
        "/api/v1/homework/my/?status=assigned",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    homeworks_data = response.json()
    homeworks = homeworks_data["items"]
    
    # Should find only assigned homework
    assigned_homeworks = [h for h in homeworks if h["title"] == "My Assigned Homework"]
    assert len(assigned_homeworks) >= 1
    
    # Test filtering by multiple statuses using comma-separated values
    response = await async_api_client.get(
        "/api/v1/homework/my/?status=assigned,in_progress",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    homeworks_data = response.json()
    homeworks = homeworks_data["items"]
    
    # Should find both assigned and in_progress homeworks
    test_homeworks = [h for h in homeworks if h["title"] in ["My Assigned Homework", "My In Progress Homework"]]
    assert len(test_homeworks) >= 2
    
    # Verify statuses
    statuses = [h["status"] for h in test_homeworks]
    assert "assigned" in statuses
    assert "in_progress" in statuses
    assert "completed" not in statuses


@pytest.mark.asyncio
async def test_homework_invalid_status_returns_400(async_api_client: AsyncClient, admin_token):
    """Test that invalid status returns 400 Bad Request, not 500"""
    # Test invalid single status
    response = await async_api_client.get(
        "/api/v1/homework/?status=invalid_status",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 400
    assert "Invalid status value" in response.json()["detail"]
    
    # Test invalid status in comma-separated list
    response = await async_api_client.get(
        "/api/v1/homework/?status=assigned,invalid_status",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 400
    assert "Invalid status value" in response.json()["detail"]
    
    # Test invalid status in /my/ endpoint
    response = await async_api_client.get(
        "/api/v1/homework/my/?status=invalid_status",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 400
    assert "Invalid status value" in response.json()["detail"]


@pytest.mark.asyncio
async def test_homework_unread_messages_count(async_api_client, test_user_pair, admin_token, test_books):
    """Test that homeworks include unread_messages count"""
    # Get mentor and student from test_user_pair
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    mentor_token = mentor_data["token"]
    student_token = student_data["token"]
    mentor_id = mentor_data["user"].id
    student_id = student_data["user"].id
    
    # Create homework
    homework_data = {
        "title": "Test Homework for Unread Messages",
        "description": "Test description for unread messages",
        "due_date": (datetime.now() + timedelta(days=7)).isoformat(),
        "student_id": student_id,
        "mentor_id": mentor_id,
        "status": HomeworkStatusEnum.assigned.value
    }
    
    homework_response = await async_api_client.post(
        "/api/v1/homework/",
        json=homework_data,
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert homework_response.status_code == 200
    homework_id = homework_response.json()["id"]
    
    # Initially, homework should have 0 unread messages
    homework_get_response = await async_api_client.get(
        f"/api/v1/homework/{homework_id}",
        headers={"Authorization": f"Bearer {student_token}"}
    )
    assert homework_get_response.status_code == 200
    homework_data = homework_get_response.json()
    assert "unread_messages" in homework_data
    assert homework_data["unread_messages"] == 0
    
    # Create unread messages for the homework (from mentor to student)
    message1_response = await async_api_client.post(
        "/api/v1/messages/",
        json={
            "content": "First unread message for homework",
            "homework_id": homework_id,
            "to_user_id": student_id,
            "is_read": False
        },
        headers={"Authorization": f"Bearer {mentor_token}"}
    )
    assert message1_response.status_code == 200
    
    message2_response = await async_api_client.post(
        "/api/v1/messages/",
        json={
            "content": "Second unread message for homework",
            "homework_id": homework_id,
            "to_user_id": student_id,
            "is_read": False
        },
        headers={"Authorization": f"Bearer {mentor_token}"}
    )
    assert message2_response.status_code == 200
    
    # Create a read message (should not count)
    message3_response = await async_api_client.post(
        "/api/v1/messages/",
        json={
            "content": "Read message for homework",
            "homework_id": homework_id,
            "to_user_id": student_id,
            "is_read": True
        },
        headers={"Authorization": f"Bearer {mentor_token}"}
    )
    assert message3_response.status_code == 200
    
    # Now homework should have 2 unread messages for the student
    homework_get_response = await async_api_client.get(
        f"/api/v1/homework/{homework_id}",
        headers={"Authorization": f"Bearer {student_token}"}
    )
    assert homework_get_response.status_code == 200
    homework_data = homework_get_response.json()
    assert homework_data["unread_messages"] == 2
    
    # Test in homework list endpoint
    homeworks_response = await async_api_client.get(
        "/api/v1/homework/my/",
        headers={"Authorization": f"Bearer {student_token}"}
    )
    assert homeworks_response.status_code == 200
    homeworks_data = homeworks_response.json()
    homeworks = homeworks_data["items"]
    
    # Find our test homework in the list
    test_homework = next((h for h in homeworks if h["id"] == homework_id), None)
    assert test_homework is not None
    assert test_homework["unread_messages"] == 2
    
    # Test that mentor sees different unread count (should be 0 since messages are TO student)
    mentor_homeworks_response = await async_api_client.get(
        "/api/v1/homework/my/",
        headers={"Authorization": f"Bearer {mentor_token}"}
    )
    assert mentor_homeworks_response.status_code == 200
    mentor_homeworks_data = mentor_homeworks_response.json()
    mentor_homeworks = mentor_homeworks_data["items"]
    
    # Find our test homework in mentor's list
    mentor_test_homework = next((h for h in mentor_homeworks if h["id"] == homework_id), None)
    assert mentor_test_homework is not None
    assert mentor_test_homework["unread_messages"] == 0  # Mentor has no unread messages


@pytest.mark.asyncio
async def test_create_homework_with_timezone_aware_datetime(async_api_client, test_admin_user):
    """Test creating homework with timezone-aware datetime"""
    headers = test_admin_user["headers"]
    
    # Create homework with timezone-aware datetime
    homework_data = {
        "title": "Test Homework with Timezone",
        "description": "Test description with timezone",
        "due_date": "2024-02-15T23:59:59Z",  # UTC timezone
        "status": HomeworkStatusEnum.assigned.value
    }
    
    response = await async_api_client.post(
        "/api/v1/homework/",
        json=homework_data,
        headers=headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Test Homework with Timezone"
    assert data["description"] == "Test description with timezone"
    assert data["due_date"] is not None
    # The due_date should be stored as timezone-naive datetime
    assert "T" in data["due_date"]  # Should contain ISO format
    assert data["status"] == HomeworkStatusEnum.assigned.value


@pytest.mark.asyncio
async def test_create_homework_with_timezone_offset_datetime(async_api_client, test_admin_user):
    """Test creating homework with timezone offset datetime"""
    headers = test_admin_user["headers"]
    
    # Create homework with timezone offset datetime
    homework_data = {
        "title": "Test Homework with Timezone Offset",
        "description": "Test description with timezone offset",
        "due_date": "2024-02-15T23:59:59+03:00",  # UTC+3 timezone
        "status": HomeworkStatusEnum.assigned.value
    }
    
    response = await async_api_client.post(
        "/api/v1/homework/",
        json=homework_data,
        headers=headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Test Homework with Timezone Offset"
    assert data["description"] == "Test description with timezone offset"
    assert data["due_date"] is not None
    # The due_date should be stored as timezone-naive datetime (converted to UTC)
    assert "T" in data["due_date"]  # Should contain ISO format
    assert data["status"] == HomeworkStatusEnum.assigned.value


@pytest.mark.asyncio
async def test_homework_filter_by_unread_messages(async_api_client: AsyncClient, test_user_pair, admin_token, test_books):
    """Test filtering homework by unread messages"""
    # Get mentor and student from test_user_pair
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    mentor_token = mentor_data["token"]
    student_token = student_data["token"]
    mentor_id = mentor_data["user"].id
    student_id = student_data["user"].id
    
    book_id = test_books[0]["id"]
    
    # Create homework
    homework_response = await async_api_client.post(
        "/api/v1/homework/",
        json={
            "title": "Test Homework for Filter",
            "description": "Test homework description for filter",
            "book_id": book_id,
            "student_id": student_id,
            "mentor_id": mentor_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert homework_response.status_code == 200
    homework_id = homework_response.json()["id"]
    
    # Test filter for homework with unread messages (should be empty initially)
    unread_homeworks_response = await async_api_client.get(
        "/api/v1/homework/?has_unread_messages=true",
        headers={"Authorization": f"Bearer {student_token}"}
    )
    assert unread_homeworks_response.status_code == 200
    unread_homeworks_data = unread_homeworks_response.json()
    unread_homeworks = unread_homeworks_data["items"]
    
    # Initially should have no homework with unread messages
    test_homework_in_unread = next((h for h in unread_homeworks if h["id"] == homework_id), None)
    assert test_homework_in_unread is None
    
    # Test filter for homework without unread messages (should include our homework)
    no_unread_homeworks_response = await async_api_client.get(
        "/api/v1/homework/?has_unread_messages=false",
        headers={"Authorization": f"Bearer {student_token}"}
    )
    assert no_unread_homeworks_response.status_code == 200
    no_unread_homeworks_data = no_unread_homeworks_response.json()
    no_unread_homeworks = no_unread_homeworks_data["items"]
    
    # Should include our homework since it has no unread messages
    test_homework_in_no_unread = next((h for h in no_unread_homeworks if h["id"] == homework_id), None)
    assert test_homework_in_no_unread is not None
    assert test_homework_in_no_unread["unread_messages"] == 0
