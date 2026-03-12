import pytest
import jwt
from datetime import datetime, timedelta, timezone
from httpx import AsyncClient
from passlib.hash import django_pbkdf2_sha256 as handler

from server.user.enums.user_enums import MentorRequestStatusEnum
from server.user.models.user import User, UserTypeEnum, MentorRequest
from server.core.postgres.setup_db import async_session
from server.user.services.jwt_auth_service import SettingsJWT
from tests.conftest import generate_unique_phone, generate_unique_email


@pytest.mark.asyncio
async def test_get_mentor_requests_unauthorized(async_api_client: AsyncClient):
    """Test getting mentor requests without authentication"""
    response = await async_api_client.get("/api/v1/mentors/mentor-requests/")
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_create_mentor_request(student_without_mentor, admin_token, async_api_client: AsyncClient):
    """Test creating a mentor request as a student"""
    student_token = student_without_mentor
    student_headers = {"Authorization": f"Bearer {student_token}"}
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    
    # Get admin ID to use as mentor
    admin_response = await async_api_client.get(
        "/api/v1/user/profile/",
        headers=admin_headers
    )
    mentor_id = admin_response.json()["id"]
    
    # Create mentor request
    response = await async_api_client.post(
        "/api/v1/mentors/mentor-requests/",
        headers=student_headers,
        json={
            "mentor_id": mentor_id,
            "title": "Test Request",
            "description": "I need help with learning"
        }
    )
    assert response.status_code == 200
    
    data = response.json()
    
    # Get student ID to verify
    student_response = await async_api_client.get(
        "/api/v1/user/profile/",
        headers=student_headers
    )
    student_id = student_response.json()["id"]
    
    assert data["student_id"] == student_id
    assert data["mentor_id"] == mentor_id
    assert data["title"] == "Test Request"
    assert data["description"] == "I need help with learning"
    assert data["status"] == MentorRequestStatusEnum.pending.value


@pytest.mark.asyncio
async def test_create_duplicate_mentor_request(async_api_client: AsyncClient, test_user_pair):
    """Test that a student cannot create multiple pending mentor requests"""
    student_data = test_user_pair["student"]
    mentor_data = test_user_pair["mentor"]
    
    # Create first mentor request
    response = await async_api_client.post(
        "/api/v1/mentors/mentor-requests/",
        headers=student_data["headers"],
        json={
            "mentor_id": mentor_data["user"].id,
            "title": "First Request",
            "description": "I need help with learning"
        }
    )
    assert response.status_code == 200
    
    # Try to create second mentor request (should fail)
    response2 = await async_api_client.post(
        "/api/v1/mentors/mentor-requests/",
        headers=student_data["headers"],
        json={
            "mentor_id": mentor_data["user"].id,
            "title": "Second Request",
            "description": "I need more help"
        }
    )
    assert response2.status_code == 400
    assert "Student already has a pending mentor request" in response2.json()["detail"]


@pytest.mark.asyncio
async def test_create_mentor_request_after_rejection(async_api_client: AsyncClient, test_student_user, test_admin_user):
    """Test that a student can create a new mentor request after previous one was rejected"""
    student_data = test_student_user
    admin_data = test_admin_user
    
    # Create first mentor request
    response = await async_api_client.post(
        "/api/v1/mentors/mentor-requests/",
        headers=student_data["headers"],
        json={
            "mentor_id": admin_data["user"].id,
            "title": "First Request",
            "description": "I need help with learning"
        }
    )
    assert response.status_code == 200
    request_id = response.json()["id"]
    
    # Reject the request (admin action)
    reject_response = await async_api_client.post(
        f"/api/v1/mentors/mentor-requests/{request_id}/reject",
        headers=admin_data["headers"]
    )
    assert reject_response.status_code == 200
    
    # Now try to create a new mentor request (should succeed)
    response2 = await async_api_client.post(
        "/api/v1/mentors/mentor-requests/",
        headers=student_data["headers"],
        json={
            "mentor_id": admin_data["user"].id,
            "title": "Second Request",
            "description": "I need help again"
        }
    )
    assert response2.status_code == 200


@pytest.mark.asyncio
async def test_get_my_requests(async_api_client: AsyncClient, test_user_pair):
    """Test getting current user's mentor requests as a student"""
    student_data = test_user_pair["student"]
    mentor_data = test_user_pair["mentor"]
    
    # First create a request
    await async_api_client.post(
        "/api/v1/mentors/mentor-requests/",
        headers=student_data["headers"],
        json={
            "mentor_id": mentor_data["user"].id,
            "title": "Test Request",
            "description": "I need help"
        }
    )
    
    # Get my requests
    response = await async_api_client.get(
        "/api/v1/mentors/mentor-requests/my/requests",
        headers=student_data["headers"]
    )
    assert response.status_code == 200
    
    data = response.json()
    assert "items" in data
    assert len(data["items"]) >= 1
    
    # Check that the request belongs to the student
    request = data["items"][0]
    assert request["student_id"] == student_data["user"].id


@pytest.mark.asyncio
async def test_get_my_pending_requests(admin_token, student_without_mentor, async_api_client: AsyncClient):
    """Test getting pending mentor requests as a mentor"""
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    
    # First create a request from student to admin
    student_token = student_without_mentor
    admin_response = await async_api_client.get(
        "/api/v1/user/profile/",
        headers=admin_headers
    )
    admin_id = admin_response.json()["id"]
    
    await async_api_client.post(
        "/api/v1/mentors/mentor-requests/",
        headers={"Authorization": f"Bearer {student_token}"},
        json={
            "mentor_id": admin_id,
            "title": "Test Request",
            "description": "I need help"
        }
    )
    
    # Get pending requests as admin
    response = await async_api_client.get(
        "/api/v1/mentors/mentor-requests/my/pending",
        headers=admin_headers
    )
    assert response.status_code == 200
    
    data = response.json()
    assert "items" in data
    assert len(data["items"]) >= 1
    
    # Check that the request is for the admin
    request = data["items"][0]
    assert request["mentor_id"] == admin_id
    assert request["status"] == MentorRequestStatusEnum.pending.value


@pytest.mark.asyncio
async def test_accept_mentor_request(async_api_client: AsyncClient, test_user_pair):
    """Test accepting a mentor request"""
    student_data = test_user_pair["student"]
    mentor_data = test_user_pair["mentor"]
    
    # Create a request first
    create_response = await async_api_client.post(
        "/api/v1/mentors/mentor-requests/",
        headers=student_data["headers"],
        json={
            "mentor_id": mentor_data["user"].id,
            "title": "Test Request",
            "description": "I need help"
        }
    )
    assert create_response.status_code == 200
    request_id = create_response.json()["id"]
    
    # Accept the request
    accept_response = await async_api_client.post(
        f"/api/v1/mentors/mentor-requests/{request_id}/accept",
        headers=mentor_data["headers"]
    )
    assert accept_response.status_code == 200
    
    data = accept_response.json()
    assert data["status"] == "accepted"


@pytest.mark.asyncio
async def test_reject_mentor_request(async_api_client: AsyncClient, test_user_pair):
    """Test rejecting a mentor request"""
    student_data = test_user_pair["student"]
    mentor_data = test_user_pair["mentor"]
    
    # Create a request first
    create_response = await async_api_client.post(
        "/api/v1/mentors/mentor-requests/",
        headers=student_data["headers"],
        json={
            "mentor_id": mentor_data["user"].id,
            "title": "Test Request",
            "description": "I need help"
        }
    )
    assert create_response.status_code == 200
    request_id = create_response.json()["id"]
    
    # Reject the request
    reject_response = await async_api_client.post(
        f"/api/v1/mentors/mentor-requests/{request_id}/reject",
        headers=mentor_data["headers"]
    )
    print(f"reject_response: {reject_response.json()}")
    assert reject_response.status_code == 200
    
    data = reject_response.json()
    assert data["status"] == "rejected"


@pytest.mark.asyncio
async def test_delete_mentor_request(async_api_client: AsyncClient, test_user_pair):
    """Test deleting a mentor request"""
    student_data = test_user_pair["student"]
    mentor_data = test_user_pair["mentor"]
    
    # Create a request first
    create_response = await async_api_client.post(
        "/api/v1/mentors/mentor-requests/",
        headers=student_data["headers"],
        json={
            "mentor_id": mentor_data["user"].id,
            "title": "Test Request",
            "description": "I need help"
        }
    )
    assert create_response.status_code == 200
    request_id = create_response.json()["id"]
    
    # Delete the request (student should be able to delete their own request)
    delete_response = await async_api_client.delete(
        f"/api/v1/mentors/mentor-requests/{request_id}",
        headers=student_data["headers"]
    )
    assert delete_response.status_code == 200


@pytest.mark.asyncio
async def test_create_mentor_request_without_student_id(async_api_client: AsyncClient, test_user_pair):
    """Test creating a mentor request without providing student_id (should use current user)"""
    student_data = test_user_pair["student"]
    mentor_data = test_user_pair["mentor"]
    
    # Create mentor request without student_id
    response = await async_api_client.post(
        "/api/v1/mentors/mentor-requests/",
        headers=student_data["headers"],
        json={
            "mentor_id": mentor_data["user"].id,
            "title": "Test Request",
            "description": "I need help"
        }
    )
    assert response.status_code == 200
    
    data = response.json()
    assert data["student_id"] == student_data["user"].id
    assert data["mentor_id"] == mentor_data["user"].id


@pytest.mark.asyncio
async def test_create_mentor_request_with_student_id_as_admin(async_api_client: AsyncClient):
    """Test creating a mentor request with specific student_id as admin"""
    # Create test users for this test
    async with async_session() as session:
        # Create test student
        student_user = User(
            email=generate_unique_email("test_student_admin"),
            first_name="Test",
            last_name="Student",
            phone=generate_unique_phone(),
            password=handler.hash("TestPassword123!"),
            type_=UserTypeEnum.user,
            active=True,
            is_email_verified=True
        )
        session.add(student_user)
        
        # Create test admin
        admin_user = User(
            email=generate_unique_email("test_admin_student"),
            first_name="Test",
            last_name="Admin",
            phone=generate_unique_phone(),
            password=handler.hash("TestPassword123!"),
            type_=UserTypeEnum.admin,
            active=True,
            is_email_verified=True
        )
        session.add(admin_user)
        
        await session.commit()
        await session.refresh(student_user)
        await session.refresh(admin_user)
        
        # Generate JWT token for admin
        jwt_settings = SettingsJWT()
        payload = {
            "user_id": admin_user.id,
            "email": admin_user.email,
            "type": admin_user.type_.value,
            "exp": datetime.now(timezone.utc) + timedelta(hours=24)
        }
        admin_token = jwt.encode(payload, jwt_settings.JWT_SECRET_KEY, algorithm=jwt_settings.JWT_ALGORITHM)
    
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    
    # Create mentor request with specific student_id as admin
    response = await async_api_client.post(
        "/api/v1/mentors/mentor-requests/",
        headers=admin_headers,
        json={
            "student_id": student_user.id,
            "mentor_id": admin_user.id,
            "title": "Admin Created Request",
            "description": "Request created by admin"
        }
    )
    assert response.status_code == 200
    
    data = response.json()
    assert data["student_id"] == student_user.id
    assert data["mentor_id"] == admin_user.id
    assert data["title"] == "Admin Created Request"


@pytest.mark.asyncio
async def test_create_mentor_request_with_student_id_as_non_admin_fails(student_without_mentor, admin_token, async_api_client: AsyncClient):
    """Test that non-admin users cannot create mentor requests for other users"""
    student_token = student_without_mentor
    student_headers = {"Authorization": f"Bearer {student_token}"}
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    
    # Get current user ID
    profile_response = await async_api_client.get(
        "/api/v1/user/profile/",
        headers=student_headers
    )
    current_user_id = profile_response.json()["id"]
    
    # Get admin ID to use as mentor
    admin_response = await async_api_client.get(
        "/api/v1/user/profile/",
        headers=admin_headers
    )
    mentor_id = admin_response.json()["id"]
    
    # Try to create mentor request for another user (should fail)
    response = await async_api_client.post(
        "/api/v1/mentors/mentor-requests/",
        headers=student_headers,
        json={
            "student_id": current_user_id + 1,  # Different user ID
            "mentor_id": mentor_id,
            "title": "Test Request",
            "description": "I need help"
        }
    )
    assert response.status_code == 403
    assert "Only admins can create mentor requests for other users" in response.json()["detail"]


@pytest.mark.asyncio
async def test_get_unassigned_mentor_requests(async_api_client: AsyncClient):
    """Test getting mentor requests including unassigned requests"""
    # Create test users for this test
    async with async_session() as session:
        # Create test student
        student_user = User(
            email=generate_unique_email("test_unassigned"),
            first_name="Test",
            last_name="Unassigned",
            phone=generate_unique_phone(),
            password=handler.hash("TestPassword123!"),
            type_=UserTypeEnum.user,
            active=True,
            is_email_verified=True
        )
        session.add(student_user)
        
        # Create test mentor
        mentor_user = User(
            email=generate_unique_email("test_mentor_unassigned"),
            first_name="Test",
            last_name="Mentor",
            phone=generate_unique_phone(),
            password=handler.hash("TestPassword123!"),
            type_=UserTypeEnum.mentor,
            active=True,
            is_email_verified=True
        )
        session.add(mentor_user)
        
        await session.commit()
        await session.refresh(student_user)
        await session.refresh(mentor_user)
        
        # Create unassigned mentor request (mentor_id is None)
        unassigned_request = MentorRequest(
            student_id=student_user.id,
            mentor_id=None,  # No mentor assigned
            title="Unassigned Request",
            description="I need help but haven't chosen a mentor",
            status=MentorRequestStatusEnum.pending
        )
        session.add(unassigned_request)
        
        # Create assigned mentor request (mentor_id is set)
        assigned_request = MentorRequest(
            student_id=student_user.id,
            mentor_id=mentor_user.id,  # Mentor assigned
            title="Assigned Request",
            description="I need help from specific mentor",
            status=MentorRequestStatusEnum.pending
        )
        session.add(assigned_request)
        
        await session.commit()
        
        # Generate JWT token for mentor
        jwt_settings = SettingsJWT()
        payload = {
            "user_id": mentor_user.id,
            "email": mentor_user.email,
            "type": mentor_user.type_.value,
            "exp": datetime.now(timezone.utc) + timedelta(hours=24)
        }
        mentor_token = jwt.encode(payload, jwt_settings.JWT_SECRET_KEY, algorithm=jwt_settings.JWT_ALGORITHM)
    
    # Test getting requests as mentor (should include unassigned requests)
    headers = {"Authorization": f"Bearer {mentor_token}"}
    response = await async_api_client.get("/api/v1/mentors/mentor-requests/", headers=headers)
    assert response.status_code == 200
    
    data = response.json()
    assert "items" in data
    assert len(data["items"]) >= 2  # Should include both assigned and unassigned requests
    
    # Verify unassigned request is included
    request_titles = [req["title"] for req in data["items"]]
    assert "Unassigned Request" in request_titles
    assert "Assigned Request" in request_titles
    
    # Verify unassigned request has mentor_id as null
    unassigned_req = next(req for req in data["items"] if req["title"] == "Unassigned Request")
    assert unassigned_req["mentor_id"] is None


@pytest.mark.asyncio
async def test_get_unassigned_mentor_requests_pagination(async_api_client: AsyncClient):
    """Test pagination for unassigned mentor requests"""
    # Create test users for this test
    async with async_session() as session:
        # Create test mentor
        mentor_user = User(
            email=generate_unique_email("test_mentor_pagination"),
            first_name="Test",
            last_name="Mentor",
            phone=generate_unique_phone(),
            password=handler.hash("TestPassword123!"),
            type_=UserTypeEnum.mentor,
            active=True,
            is_email_verified=True
        )
        session.add(mentor_user)
        await session.commit()
        await session.refresh(mentor_user)
        
        # Create multiple students with unassigned requests
        for i in range(15):  # Create 15 unassigned requests
            student_user = User(
                email=generate_unique_email(f"test_student_pagination_{i}"),
                first_name=f"Test{i}",
                last_name="Student",
                phone=generate_unique_phone(),
                password=handler.hash("TestPassword123!"),
                type_=UserTypeEnum.user,
                active=True,
                is_email_verified=True
            )
            session.add(student_user)
            await session.flush()
            
            # Create unassigned mentor request
            mentor_request = MentorRequest(
                student_id=student_user.id,
                title=f"Test Request {i}",
                description=f"Test Description {i}",
                status=MentorRequestStatusEnum.pending
            )
            session.add(mentor_request)
        
        await session.commit()
        
        # Generate JWT token for mentor
        from server.user.services.jwt_auth_service import SettingsJWT
        from tests.conftest import create_jwt_token
        
        jwt_settings = SettingsJWT()
        token = create_jwt_token(
            mentor_user.id, 
            mentor_user.email, 
            mentor_user.type_.value, 
            jwt_settings.JWT_SECRET_KEY, 
            jwt_settings.JWT_ALGORITHM
        )
        headers = {"Authorization": f"Bearer {token}"}
    
    # Test first page (default size is usually 10)
    response = await async_api_client.get("/api/v1/mentors/mentor-requests/unassigned/", headers=headers)
    assert response.status_code == 200
    
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert "page" in data
    assert "size" in data
    assert "pages" in data
    
    # Should have items on first page (default size might be larger than 10)
    assert len(data["items"]) >= 10
    assert data["total"] >= 15  # May have more due to other tests
    assert data["page"] == 1
    
    # Test second page (if there are multiple pages)
    if data["pages"] > 1:
        response = await async_api_client.get("/api/v1/mentors/mentor-requests/unassigned/?page=2", headers=headers)
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["items"]) >= 0  # May have remaining items
        assert data["page"] == 2
    
    # Test with custom page size
    response = await async_api_client.get("/api/v1/mentors/mentor-requests/unassigned/?size=5", headers=headers)
    assert response.status_code == 200
    
    data = response.json()
    assert len(data["items"]) == 5
    assert data["size"] == 5
    assert data["pages"] >= 3  # May have more due to other tests


@pytest.mark.asyncio
async def test_get_unassigned_mentor_requests_as_student_fails(async_api_client: AsyncClient):
    """Test that students cannot access unassigned mentor requests"""
    # Create test student
    async with async_session() as session:
        student_user = User(
            email=generate_unique_email("test_student_unassigned"),
            first_name="Test",
            last_name="Student",
            phone=generate_unique_phone(),
            password=handler.hash("TestPassword123!"),
            type_=UserTypeEnum.user,
            active=True,
            is_email_verified=True
        )
        session.add(student_user)
        await session.commit()
        await session.refresh(student_user)
        
        # Generate JWT token for student
        jwt_settings = SettingsJWT()
        payload = {
            "user_id": student_user.id,
            "email": student_user.email,
            "type": student_user.type_.value,
            "exp": datetime.now(timezone.utc) + timedelta(hours=24)
        }
        student_token = jwt.encode(payload, jwt_settings.JWT_SECRET_KEY, algorithm=jwt_settings.JWT_ALGORITHM)
    
    # Test that student cannot access unassigned requests
    headers = {"Authorization": f"Bearer {student_token}"}
    response = await async_api_client.get("/api/v1/mentors/mentor-requests/unassigned/", headers=headers)
    assert response.status_code == 403
    assert "Only mentors and administrators can view unassigned mentor requests" in response.json()["detail"]


@pytest.mark.asyncio
async def test_create_mentor_request_with_student_id_as_non_admin_fails(student_without_mentor, admin_token, async_api_client: AsyncClient):
    """Test that non-admin users cannot create mentor requests for other users"""
    student_token = student_without_mentor
    student_headers = {"Authorization": f"Bearer {student_token}"}
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    
    # Get current user ID
    profile_response = await async_api_client.get(
        "/api/v1/user/profile/",
        headers=student_headers
    )
    current_user_id = profile_response.json()["id"]
    
    # Get admin ID to use as mentor
    admin_response = await async_api_client.get(
        "/api/v1/user/profile/",
        headers=admin_headers
    )
    mentor_id = admin_response.json()["id"]
    
    # Try to create mentor request for another user (should fail)
    response = await async_api_client.post(
        "/api/v1/mentors/mentor-requests/",
        headers=student_headers,
        json={
            "student_id": current_user_id + 1,  # Different user ID
            "mentor_id": mentor_id,
            "title": "Test Request",
            "description": "I need help"
        }
    )
    assert response.status_code == 403
    assert "Only admins can create mentor requests for other users" in response.json()["detail"]

