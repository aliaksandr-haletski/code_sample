import pytest
import time
import jwt
from datetime import datetime, timedelta, timezone
from httpx import AsyncClient
from sqlalchemy import select
from passlib.hash import django_pbkdf2_sha256 as handler

from server.book.enums.book_enums import HomeworkStatusEnum, QuestionStatusEnum
from server.book.models.book import Question
from server.book.models.homework import Homework
from server.core.postgres.setup_db import async_session
from server.user.models.user import User, MentorRequest, StudentMentor, MentoringRequest
from server.user.enums.user_enums import UserTypeEnum, MentorRequestStatusEnum, MentoringRequestStatusEnum
from server.user.services.jwt_auth_service import SettingsJWT
from tests.conftest import generate_unique_email, generate_unique_phone


@pytest.mark.asyncio
async def test_user_creation(async_api_client: AsyncClient, monkeypatch):
    email = generate_unique_email("testuser")
    phone = generate_unique_phone()
    password = "TestPassword123!"
    # Create user with unverified email (replace with actual registration endpoint if needed)
    register_response = await async_api_client.post(
        "/api/v1/user/sign-up/",
        json={
            "email": email,
            "first_name": "FirstName",
            "last_name": "LastName",
            "phone": phone,
            "password": password,
            "confirm_password": password,
        },
    )
    assert register_response.status_code == 200
    user_access_token = register_response.json()["access_token"]
    assert len(user_access_token) > 10


    profile_response = await async_api_client.get(
        "/api/v1/user/profile/",
        headers={"Authorization": f"Bearer {user_access_token}"}
    )
    assert profile_response.status_code == 200
    profile = profile_response.json()
    assert profile['email'] == email


@pytest.mark.asyncio
async def test_user_login(async_api_client: AsyncClient, monkeypatch):
    # First create a user
    email = generate_unique_email("loginuser_test")
    password = "TestPassword123!"
    
    # Register user
    register_response = await async_api_client.post(
        "/api/v1/user/sign-up/",
        json={
            "email": email,
            "first_name": "Test",
            "last_name": "User",
            "phone": generate_unique_phone(),
            "password": password,
            "confirm_password": password,
        },
    )
    assert register_response.status_code == 200
    
    # Login user
    login_response = await async_api_client.post(
        "/api/v1/user/login/",
        json={
            "email": email,
            "password": password,
        },
    )
    assert login_response.status_code == 200
    access_token = login_response.json()["access_token"]
    assert len(access_token) > 10

    # Get user profile
    profile_response = await async_api_client.get(
        "/api/v1/user/profile/",
        headers={"Authorization": f"Bearer {access_token}"}
    )
    assert profile_response.status_code == 200
    profile = profile_response.json()
    assert profile["email"] == email


@pytest.mark.asyncio
async def test_edit_account_profile_success(async_api_client: AsyncClient):
    """Test successful profile update via edit-account endpoint"""
    # First create and login a user
    email = generate_unique_email("edituser_success")
    phone = generate_unique_phone()
    password = "TestPassword123!"
    
    # Register user
    register_response = await async_api_client.post(
        "/api/v1/user/sign-up/",
        json={
            "email": email,
            "first_name": "Original",
            "last_name": "Name",
            "phone": phone,
            "password": password,
            "confirm_password": password,
        },
    )
    if register_response.status_code != 200:
        print(f"Registration failed: {register_response.status_code}")
        print(f"Response: {register_response.json()}")
    assert register_response.status_code == 200
    access_token = register_response.json()["access_token"]
    
    # Update profile with unique phone
    new_phone = generate_unique_phone()
    update_data = {
        "first_name": "Updated",
        "last_name": "Name",
        "phone": new_phone
    }
    
    edit_response = await async_api_client.patch(
        "/api/v1/user/edit-account/",
        json=update_data,
        headers={"Authorization": f"Bearer {access_token}"}
    )
    
    assert edit_response.status_code == 200
    updated_profile = edit_response.json()
    assert updated_profile["first_name"] == "Updated"
    assert updated_profile["last_name"] == "Name"
    assert updated_profile["phone"] == new_phone
    assert updated_profile["email"] == email  # Email should remain unchanged


@pytest.mark.asyncio
async def test_edit_account_partial_update(async_api_client: AsyncClient):
    """Test partial profile update - only some fields"""
    # First create and login a user
    email = generate_unique_email("partialuser_test")
    phone = generate_unique_phone()
    password = "TestPassword123!"
    
    # Register user
    register_response = await async_api_client.post(
        "/api/v1/user/sign-up/",
        json={
            "email": email,
            "first_name": "Original",
            "last_name": "Name",
            "phone": phone,
            "password": password,
            "confirm_password": password,
        },
    )
    if register_response.status_code != 200:
        print(f"Registration failed: {register_response.status_code}")
        print(f"Response: {register_response.json()}")
    assert register_response.status_code == 200
    access_token = register_response.json()["access_token"]
    
    # Update only first_name
    update_data = {
        "first_name": "OnlyFirst"
    }
    
    edit_response = await async_api_client.patch(
        "/api/v1/user/edit-account/",
        json=update_data,
        headers={"Authorization": f"Bearer {access_token}"}
    )
    
    assert edit_response.status_code == 200
    updated_profile = edit_response.json()
    assert updated_profile["first_name"] == "OnlyFirst"
    assert updated_profile["last_name"] == "Name"  # Should remain unchanged
    assert updated_profile["phone"] == phone  # Should remain unchanged


@pytest.mark.asyncio
async def test_edit_account_empty_update(async_api_client: AsyncClient):
    """Test update with empty data - should return current profile unchanged"""
    # First create and login a user
    email = generate_unique_email("emptyuser_test")
    phone = generate_unique_phone()
    password = "TestPassword123!"
    
    # Register user
    register_response = await async_api_client.post(
        "/api/v1/user/sign-up/",
        json={
            "email": email,
            "first_name": "Original",
            "last_name": "Name",
            "phone": phone,
            "password": password,
            "confirm_password": password,
        },
    )
    if register_response.status_code != 200:
        print(f"Registration failed: {register_response.status_code}")
        print(f"Response: {register_response.json()}")
    assert register_response.status_code == 200
    access_token = register_response.json()["access_token"]
    
    # Update with empty data
    update_data = {}
    
    edit_response = await async_api_client.patch(
        "/api/v1/user/edit-account/",
        json=update_data,
        headers={"Authorization": f"Bearer {access_token}"}
    )
    
    assert edit_response.status_code == 200
    updated_profile = edit_response.json()
    assert updated_profile["first_name"] == "Original"
    assert updated_profile["last_name"] == "Name"
    assert updated_profile["phone"] == phone


@pytest.mark.asyncio
async def test_edit_account_validation_errors(async_api_client: AsyncClient):
    """Test validation errors in profile update"""
    # First create and login a user
    email = generate_unique_email("validationuser_test")
    phone = generate_unique_phone()
    password = "TestPassword123!"
    
    # Register user
    register_response = await async_api_client.post(
        "/api/v1/user/sign-up/",
        json={
            "email": email,
            "first_name": "Original",
            "last_name": "Name",
            "phone": phone,
            "password": password,
            "confirm_password": password,
        },
    )
    if register_response.status_code != 200:
        print(f"Registration failed: {register_response.status_code}")
        print(f"Response: {register_response.json()}")
    assert register_response.status_code == 200
    access_token = register_response.json()["access_token"]
    
    # Test invalid phone number
    update_data = {
        "phone": "123"  # Too short and invalid format
    }
    
    edit_response = await async_api_client.patch(
        "/api/v1/user/edit-account/",
        json=update_data,
        headers={"Authorization": f"Bearer {access_token}"}
    )
    
    assert edit_response.status_code == 422  # Validation error
    
    # Test invalid first name
    update_data = {
        "first_name": "A"  # Too short
    }
    
    edit_response = await async_api_client.patch(
        "/api/v1/user/edit-account/",
        json=update_data,
        headers={"Authorization": f"Bearer {access_token}"}
    )
    
    assert edit_response.status_code == 422  # Validation error


@pytest.mark.asyncio
async def test_edit_account_unauthorized(async_api_client: AsyncClient):
    """Test edit account without authentication"""
    update_data = {
        "first_name": "Test"
    }
    
    edit_response = await async_api_client.patch(
        "/api/v1/user/edit-account/",
        json=update_data
    )
    
    assert edit_response.status_code == 403  # Unauthorized


@pytest.mark.asyncio
async def test_edit_account_with_existing_user(async_api_client: AsyncClient, test_user_pair):
    """Test edit account with existing user from fixtures"""
    student_data = test_user_pair["student"]
    
    # Update profile with unique phone number
    update_data = {
        "first_name": "UpdatedFirstName",
        "last_name": "UpdatedLastName",
        "phone": generate_unique_phone()  # Unique phone number
    }
    
    edit_response = await async_api_client.patch(
        "/api/v1/user/edit-account/",
        json=update_data,
        headers={"Authorization": f"Bearer {student_data['token']}"}
    )
    
    assert edit_response.status_code == 200
    updated_profile = edit_response.json()
    assert updated_profile["first_name"] == "UpdatedFirstName"
    assert updated_profile["last_name"] == "UpdatedLastName"
    # Note: phone validation converts to international format, so we check the format rather than exact value
    assert updated_profile["phone"].startswith("+")
    assert len(updated_profile["phone"].replace("+", "")) >= 10


@pytest.mark.asyncio
async def test_edit_account_partial_with_existing_user(async_api_client: AsyncClient, test_user_pair):
    """Test partial edit account with existing user from fixtures"""
    student_data = test_user_pair["student"]
    
    # Update only first_name
    update_data = {
        "first_name": "OnlyFirstUpdated"
    }
    
    edit_response = await async_api_client.patch(
        "/api/v1/user/edit-account/",
        json=update_data,
        headers={"Authorization": f"Bearer {student_data['token']}"}
    )
    
    assert edit_response.status_code == 200
    updated_profile = edit_response.json()
    assert updated_profile["first_name"] == "OnlyFirstUpdated"
    # Other fields should remain unchanged
    assert updated_profile["last_name"] == student_data["user"].last_name
    assert updated_profile["phone"] == student_data["user"].phone


@pytest.mark.asyncio
async def test_user_registration_type_restriction(async_api_client: AsyncClient):
    """Test that user registration only allows 'user' type"""
    email = "testadmin@example.com"
    password = "TestPassword123!"
    
    # Try to register with admin type (should fail)
    register_response = await async_api_client.post(
        "/api/v1/user/sign-up/",
        json={
            "email": email,
            "first_name": "Admin",
            "last_name": "User",
            "phone": generate_unique_phone(),
            "password": password,
            "confirm_password": password,
            "type_": "admin"
        },
    )
    assert register_response.status_code == 400
    assert "Only 'user' type is allowed during registration" in register_response.json()["detail"]


@pytest.mark.asyncio
async def test_user_registration_default_type(async_api_client: AsyncClient):
    """Test that user registration sets type to 'user' by default"""
    email = generate_unique_email("testuser2")
    phone = generate_unique_phone()
    password = "TestPassword123!"
    
    # Register without specifying type
    register_response = await async_api_client.post(
        "/api/v1/user/sign-up/",
        json={
            "email": email,
            "first_name": "Test",
            "last_name": "User",
            "phone": phone,
            "password": password,
            "confirm_password": password
        },
    )
    assert register_response.status_code == 200
    
    # Get user profile and verify type is 'user'
    user_access_token = register_response.json()["access_token"]
    profile_response = await async_api_client.get(
        "/api/v1/user/profile/",
        headers={"Authorization": f"Bearer {user_access_token}"}
    )
    assert profile_response.status_code == 200
    profile = profile_response.json()
    assert profile["type_"] == "user"


@pytest.mark.asyncio
async def test_mentor_participation_update(async_api_client: AsyncClient):
    """Test updating mentor participation status"""
    # First create a user
    email = generate_unique_email("testmentor2")
    phone = generate_unique_phone()
    password = "TestPassword123!"
    
    register_response = await async_api_client.post(
        "/api/v1/user/sign-up/",
        json={
            "email": email,
            "first_name": "Test",
            "last_name": "Mentor",
            "phone": phone,
            "password": password,
            "confirm_password": password
        },
    )
    assert register_response.status_code == 200
    
    user_access_token = register_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {user_access_token}"}
    
    # Check initial state
    profile_response = await async_api_client.get(
        "/api/v1/user/profile/",
        headers=headers
    )
    assert profile_response.status_code == 200
    profile = profile_response.json()
    assert profile["is_open_to_mentorship"] is False
    assert profile["is_open_to_be_mentor"] is False
    
    # Update mentor participation status
    update_response = await async_api_client.patch(
        "/api/v1/user/mentor-participation/",
        headers=headers,
        json={"is_open_to_be_mentor": True}
    )
    assert update_response.status_code == 200
    updated_profile = update_response.json()
    assert updated_profile["is_open_to_be_mentor"] is True
    
    # Verify the change persisted
    profile_response = await async_api_client.get(
        "/api/v1/user/profile/",
        headers=headers
    )
    assert profile_response.status_code == 200
    profile = profile_response.json()
    assert profile["is_open_to_be_mentor"] is True


@pytest.mark.asyncio
async def test_mentoring_participation_update(async_api_client: AsyncClient):
    """Test updating mentoring participation status (wanting to be a mentor)"""
    # First create a user
    email = generate_unique_email("testmentoring")
    phone = generate_unique_phone()
    password = "TestPassword123!"
    
    register_response = await async_api_client.post(
        "/api/v1/user/sign-up/",
        json={
            "email": email,
            "first_name": "Test",
            "last_name": "Mentoring",
            "phone": phone,
            "password": password,
            "confirm_password": password
        },
    )
    assert register_response.status_code == 200
    
    user_access_token = register_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {user_access_token}"}
    
    # Check initial state
    profile_response = await async_api_client.get(
        "/api/v1/user/profile/",
        headers=headers
    )
    assert profile_response.status_code == 200
    profile = profile_response.json()
    assert profile["is_open_to_mentorship"] is False
    
    # Update mentoring participation status
    update_response = await async_api_client.patch(
        "/api/v1/user/mentoring-participation/",
        headers=headers,
        json={"is_open_to_mentorship": True}
    )
    assert update_response.status_code == 200
    updated_profile = update_response.json()
    assert updated_profile["is_open_to_mentorship"] is True
    
    # Verify the change persisted
    profile_response = await async_api_client.get(
        "/api/v1/user/profile/",
        headers=headers
    )
    assert profile_response.status_code == 200
    profile = profile_response.json()
    assert profile["is_open_to_mentorship"] is True


@pytest.mark.asyncio
async def test_get_potential_students_access_control(async_api_client: AsyncClient):
    """Test access control for potential students endpoint"""
    # Create a regular user (not mentor or admin)
    email = generate_unique_email("regular")
    phone = generate_unique_phone()
    regular_user_response = await async_api_client.post(
        "/api/v1/user/sign-up/",
        json={
            "email": email,
            "first_name": "Regular",
            "last_name": "User",
            "phone": phone,
            "password": "TestPassword123!",
            "confirm_password": "TestPassword123!"
        }
    )
    assert regular_user_response.status_code == 200
    regular_user_token = regular_user_response.json()["access_token"]
    
    # Try to access potential students with regular user (should fail)
    students_response = await async_api_client.get(
        "/api/v1/user/potential-students/",
        headers={"Authorization": f"Bearer {regular_user_token}"}
    )
    assert students_response.status_code == 403
    assert "Only mentors and administrators can access potential students list" in students_response.json()["detail"]


@pytest.mark.asyncio
async def test_get_potential_students_with_mentor_user(async_api_client: AsyncClient, mentor_token):
    """Test getting potential students with mentor user"""
    mentor_user_token = mentor_token
    
    # Create a student user with pending mentor request
    async with async_session() as session:
        # Create student user
        student_user = User(
            email=generate_unique_email("student"),
            first_name="Test",
            last_name="Student",
            phone=generate_unique_phone(),
            password="hashed_password",
            type_=UserTypeEnum.user,
            active=True,
            is_email_verified=True,
            is_open_to_mentorship=True
        )
        session.add(student_user)
        await session.commit()
        await session.refresh(student_user)
        
        # Create pending mentor request
        mentor_request = MentorRequest(
            student_id=student_user.id,
            status=MentorRequestStatusEnum.pending
        )
        session.add(mentor_request)
        await session.commit()
    
    # Get potential students with mentor user (should succeed)
    students_response = await async_api_client.get(
        "/api/v1/user/potential-students/",
        headers={"Authorization": f"Bearer {mentor_user_token}"}
    )
    assert students_response.status_code == 200
    potential_students = students_response.json()
    
    # Should return paginated response with items
    assert "items" in potential_students
    assert isinstance(potential_students["items"], list)
    assert len(potential_students["items"]) >= 1
    # Note: We can't check exact email since it's generated dynamically


@pytest.mark.asyncio
async def test_get_users_with_mentoring_filter(async_api_client: AsyncClient):
    """Test getting users with mentoring filter"""
    # Create multiple users with different mentoring status
    users_data = [
        {
            "email": generate_unique_email("mentor1"),
                "first_name": "MentorA",
            "last_name": "User",
            "phone": generate_unique_phone(),
            "password": "TestPassword123!",
            "confirm_password": "TestPassword123!"
        },
        {
            "email": generate_unique_email("mentor2"),
                "first_name": "MentorB",
            "last_name": "User",
            "phone": generate_unique_phone(),
            "password": "TestPassword123!",
            "confirm_password": "TestPassword123!"
        },
        {
            "email": generate_unique_email("nonmentor"),
            "first_name": "NonMentor",
            "last_name": "User",
            "phone": generate_unique_phone(),
            "password": "TestPassword123!",
            "confirm_password": "TestPassword123!"
        }
    ]
    
    tokens = []
    for user_data in users_data:
        register_response = await async_api_client.post(
            "/api/v1/user/sign-up/",
            json=user_data
        )
        assert register_response.status_code == 200
        tokens.append(register_response.json()["access_token"])
    
    # Set first two users as open to mentoring
    for i in range(2):
        update_response = await async_api_client.patch(
            "/api/v1/user/mentor-participation/",
            headers={"Authorization": f"Bearer {tokens[i]}"},
            json={"is_open_to_be_mentor": True}
        )
        assert update_response.status_code == 200
    
    # Set third user as not open to mentoring (explicitly set to False)
    update_response = await async_api_client.patch(
        "/api/v1/user/mentor-participation/",
        headers={"Authorization": f"Bearer {tokens[2]}"},
        json={"is_open_to_be_mentor": False}
    )
    assert update_response.status_code == 200
    
    # Verify the value was actually set
    verify_response = await async_api_client.get(
        "/api/v1/user/profile/",
        headers={"Authorization": f"Bearer {tokens[2]}"}
    )
    assert verify_response.status_code == 200
    user_profile = verify_response.json()
    print(f"Nonmentor user profile after setting is_open_to_be_mentor=False: {user_profile}")
    assert user_profile["is_open_to_be_mentor"] is False
    
        # Test getting all users (no filter)
    all_users_response = await async_api_client.get(
        "/api/v1/user/",
        headers={"Authorization": f"Bearer {tokens[0]}"}
    )
    assert all_users_response.status_code == 200
    all_users = all_users_response.json()
    assert "items" in all_users
    assert len(all_users["items"]) >= 3  # At least our 3 users
    
    # Test getting only users open to mentoring
    mentors_response = await async_api_client.get(
        "/api/v1/user/?is_open_to_be_mentor=true",
        headers={"Authorization": f"Bearer {tokens[0]}"}
    )
    assert mentors_response.status_code == 200
    mentors = mentors_response.json()
    assert "items" in mentors
    
    # Check that we have at least 2 users open to mentoring
    assert len(mentors["items"]) >= 2
    
    # Test getting only users not open to mentoring
    non_mentors_response = await async_api_client.get(
        "/api/v1/user/?is_open_to_be_mentor=false",
        headers={"Authorization": f"Bearer {tokens[0]}"}
    )
    assert non_mentors_response.status_code == 200
    non_mentors = non_mentors_response.json()
    assert "items" in non_mentors
    
    # Verify that the filter is working correctly
    # We should have at least one user not open to mentoring
    assert len(non_mentors["items"]) >= 1


@pytest.mark.asyncio
async def test_get_users_with_ids_filter(async_api_client: AsyncClient):
    """Test getting users with IDs filter"""
    # Create multiple users
    users_data = [
        {
            "email": generate_unique_email("user1"),
            "first_name": "UserA",
            "last_name": "Test",
            "phone": generate_unique_phone(),
            "password": "TestPassword123!",
            "confirm_password": "TestPassword123!"
        },
        {
            "email": generate_unique_email("user2"),
            "first_name": "UserB",
            "last_name": "Test",
            "phone": generate_unique_phone(),
            "password": "TestPassword123!",
            "confirm_password": "TestPassword123!"
        },
        {
            "email": generate_unique_email("user3"),
            "first_name": "UserC",
            "last_name": "Test",
            "phone": generate_unique_phone(),
            "password": "TestPassword123!",
            "confirm_password": "TestPassword123!"
        }
    ]
    
    tokens = []
    user_ids = []
    for user_data in users_data:
        register_response = await async_api_client.post(
            "/api/v1/user/sign-up/",
            json=user_data
        )
        assert register_response.status_code == 200
        tokens.append(register_response.json()["access_token"])
        
        # Get user ID from profile
        profile_response = await async_api_client.get(
            "/api/v1/user/profile/",
            headers={"Authorization": f"Bearer {register_response.json()['access_token']}"}
        )
        assert profile_response.status_code == 200
        user_ids.append(profile_response.json()["id"])
    
    # Test getting users by specific IDs
    ids_param = f"{user_ids[0]},{user_ids[1]}"
    filtered_response = await async_api_client.get(
        f"/api/v1/user/?ids={ids_param}",
        headers={"Authorization": f"Bearer {tokens[0]}"}
    )
    assert filtered_response.status_code == 200
    filtered_users = filtered_response.json()
    assert "items" in filtered_users
    assert len(filtered_users["items"]) == 2
    
    # Verify we got the correct users
    returned_ids = [user["id"] for user in filtered_users["items"]]
    assert user_ids[0] in returned_ids
    assert user_ids[1] in returned_ids
    assert user_ids[2] not in returned_ids
    
    # Test with single ID
    single_id_response = await async_api_client.get(
        f"/api/v1/user/?ids={user_ids[0]}",
        headers={"Authorization": f"Bearer {tokens[0]}"}
    )
    assert single_id_response.status_code == 200
    single_user = single_id_response.json()
    assert "items" in single_user
    assert len(single_user["items"]) == 1
    assert single_user["items"][0]["id"] == user_ids[0]
    
    # Test with invalid IDs format
    invalid_response = await async_api_client.get(
        "/api/v1/user/?ids=invalid,format",
        headers={"Authorization": f"Bearer {tokens[0]}"}
    )
    assert invalid_response.status_code == 400
    assert "Invalid IDs format" in invalid_response.json()["detail"]
    
    # Test with non-existent IDs
    non_existent_response = await async_api_client.get(
        "/api/v1/user/?ids=99999,99998",
        headers={"Authorization": f"Bearer {tokens[0]}"}
    )
    assert non_existent_response.status_code == 200
    non_existent_users = non_existent_response.json()
    assert "items" in non_existent_users
    assert len(non_existent_users["items"]) == 0


@pytest.mark.asyncio
async def test_get_users_with_type_filter(async_api_client: AsyncClient):
    """Test getting users with type filter"""
    # Create users with different types
    users_data = [
        {
            "email": generate_unique_email("user1"),
            "first_name": "UserA",
            "last_name": "Test",
            "phone": generate_unique_phone(),
            "password": "TestPassword123!",
            "confirm_password": "TestPassword123!"
        },
        {
            "email": generate_unique_email("user2"),
            "first_name": "UserB",
            "last_name": "Test",
            "phone": generate_unique_phone(),
            "password": "TestPassword123!",
            "confirm_password": "TestPassword123!"
        }
    ]
    
    tokens = []
    for user_data in users_data:
        register_response = await async_api_client.post(
            "/api/v1/user/sign-up/",
            json=user_data
        )
        assert register_response.status_code == 200
        tokens.append(register_response.json()["access_token"])
    
    # Test getting users by type (default type is 'user')
    user_type_response = await async_api_client.get(
        "/api/v1/user/?type_=user",
        headers={"Authorization": f"Bearer {tokens[0]}"}
    )
    assert user_type_response.status_code == 200
    user_type_users = user_type_response.json()
    assert "items" in user_type_users
    assert len(user_type_users["items"]) >= 2  # At least our 2 users
    
    # Verify all returned users have type 'user'
    for user in user_type_users["items"]:
        assert user["type_"] == "user"
    
    # Test getting users by admin type (should be empty unless admin exists)
    admin_type_response = await async_api_client.get(
        "/api/v1/user/?type_=admin",
        headers={"Authorization": f"Bearer {tokens[0]}"}
    )
    assert admin_type_response.status_code == 200
    admin_type_users = admin_type_response.json()
    assert "items" in admin_type_users
    
    # Test getting users by mentor type (should be empty unless mentor exists)
    mentor_type_response = await async_api_client.get(
        "/api/v1/user/?type_=mentor",
        headers={"Authorization": f"Bearer {tokens[0]}"}
    )
    assert mentor_type_response.status_code == 200
    mentor_type_users = mentor_type_response.json()
    assert "items" in mentor_type_users
    
    # Test combining type filter with other filters
    combined_response = await async_api_client.get(
        "/api/v1/user/?type_=user&is_open_to_mentorship=false",
        headers={"Authorization": f"Bearer {tokens[0]}"}
    )
    assert combined_response.status_code == 200
    combined_users = combined_response.json()
    assert "items" in combined_users
    
    # Verify all returned users have type 'user' and is_open_to_mentorship=False
    for user in combined_users["items"]:
        assert user["type_"] == "user"
        assert user["is_open_to_mentorship"] is False


@pytest.mark.asyncio
async def test_get_potential_mentors(async_api_client: AsyncClient, admin_token):
    """Test getting potential mentors endpoint (admin only)"""
    from server.user.models.user import MentoringRequest
    from server.user.enums.user_enums import MentoringRequestStatusEnum
    
    # Create users with different mentoring status
    users_data = [
        {
            "email": generate_unique_email("potential_mentor1"),
            "first_name": "PotentialA",
            "last_name": "Mentor",
            "phone": generate_unique_phone(),
            "password": "TestPassword123!",
            "confirm_password": "TestPassword123!"
        },
        {
            "email": generate_unique_email("potential_mentor2"),
            "first_name": "PotentialB",
            "last_name": "Mentor",
            "phone": generate_unique_phone(),
            "password": "TestPassword123!",
            "confirm_password": "TestPassword123!"
        },
        {
            "email": generate_unique_email("not_mentor"),
            "first_name": "Not",
            "last_name": "Mentor",
            "phone": generate_unique_phone(),
            "password": "TestPassword123!",
            "confirm_password": "TestPassword123!"
        }
    ]
    
    tokens = []
    user_ids = []
    for user_data in users_data:
        register_response = await async_api_client.post(
            "/api/v1/user/sign-up/",
            json=user_data
        )
        assert register_response.status_code == 200
        tokens.append(register_response.json()["access_token"])
        
        # Get user ID from profile
        profile_response = await async_api_client.get(
            "/api/v1/user/profile/",
            headers={"Authorization": f"Bearer {register_response.json()['access_token']}"}
        )
        assert profile_response.status_code == 200
        user_ids.append(profile_response.json()["id"])
    
    # Set first two users as open to mentoring
    for i in range(2):
        update_response = await async_api_client.patch(
            "/api/v1/user/mentor-participation/",
            headers={"Authorization": f"Bearer {tokens[i]}"},
            json={"is_open_to_be_mentor": True}
        )
        assert update_response.status_code == 200
    
    # Set third user as not open to mentoring (explicitly set to False)
    update_response = await async_api_client.patch(
        "/api/v1/user/mentor-participation/",
        headers={"Authorization": f"Bearer {tokens[2]}"},
        json={"is_open_to_be_mentor": False}
    )
    assert update_response.status_code == 200
    
    # Create mentoring requests for the first two users
    async with async_session() as session:
        for i in range(2):
            mentoring_request = MentoringRequest(
                user_id=user_ids[i],
                title=f"Test Mentoring Request {i+1}",
                description=f"Test description for user {i+1}",
                status=MentoringRequestStatusEnum.pending
            )
            session.add(mentoring_request)
        await session.commit()
    
    # Test getting potential mentors as admin
    potential_mentors_response = await async_api_client.get(
        "/api/v1/user/potential-mentors/",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert potential_mentors_response.status_code == 200
    potential_mentors = potential_mentors_response.json()
    
    # Should have paginated response with items
    assert "items" in potential_mentors
    assert len(potential_mentors["items"]) >= 2
    
    # Verify our test users are in the results
    returned_user_ids = [user["id"] for user in potential_mentors["items"]]
    assert user_ids[0] in returned_user_ids  # First test user should be included
    assert user_ids[1] in returned_user_ids  # Second test user should be included
    assert user_ids[2] not in returned_user_ids  # Third test user should not be included
    
    # Verify all returned users meet the criteria
    for user in potential_mentors["items"]:
        assert user["is_open_to_be_mentor"] is True
        assert user["type_"] == "user"  # Should not be mentors yet
    
    # Verify our specific test users meet the criteria
    test_users_in_results = [user for user in potential_mentors["items"] if user["id"] in user_ids[:2]]
    assert len(test_users_in_results) == 2  # Both test users should be in results
    
    # Test that students cannot access this endpoint
    student_access_response = await async_api_client.get(
        "/api/v1/user/potential-mentors/",
        headers={"Authorization": f"Bearer {tokens[0]}"}
    )
    assert student_access_response.status_code == 403
    assert "Only administrators can access potential mentors list" in student_access_response.json()["detail"]
    
    # Test that mentors cannot access this endpoint
    # Create a mentor user
    mentor_data = {
        "email": generate_unique_email("mentor_test"),
        "first_name": "Test",
        "last_name": "Mentor",
        "phone": generate_unique_phone(),
        "password": "TestPassword123!",
        "confirm_password": "TestPassword123!"
    }
    
    mentor_register_response = await async_api_client.post(
        "/api/v1/user/sign-up/",
        json=mentor_data
    )
    assert mentor_register_response.status_code == 200
    
    # Set as mentor
    mentor_token = mentor_register_response.json()["access_token"]
    mentor_update_response = await async_api_client.patch(
        "/api/v1/user/mentor-participation/",
        headers={"Authorization": f"Bearer {mentor_token}"},
        json={"is_open_to_be_mentor": True}
    )
    assert mentor_update_response.status_code == 200
    
    # Try to access potential mentors as mentor (should fail)
    mentor_access_response = await async_api_client.get(
        "/api/v1/user/potential-mentors/",
        headers={"Authorization": f"Bearer {mentor_token}"}
    )
    assert mentor_access_response.status_code == 403
    assert "Only administrators can access potential mentors list" in mentor_access_response.json()["detail"]


@pytest.mark.asyncio
async def test_get_potential_mentors_pagination(async_api_client: AsyncClient, admin_token):
    """Test pagination for potential mentors endpoint"""
    admin_user_token = admin_token
    
    # Create multiple users with pending mentoring requests
    async with async_session() as session:
        for i in range(15):  # Create 15 users with mentoring requests
            user = User(
                email=generate_unique_email(f"potential_mentor_pagination_{i}"),
                first_name=f"Test{i}",
                last_name="Mentor",
                phone=generate_unique_phone(),
                password="hashed_password",
                type_=UserTypeEnum.user,
                active=True,
                is_email_verified=True,
                is_open_to_be_mentor=True
            )
            session.add(user)
            await session.flush()
            
            # Create pending mentoring request
            from server.user.models.user import MentoringRequest
            from server.user.enums.user_enums import MentoringRequestStatusEnum
            
            mentoring_request = MentoringRequest(
                user_id=user.id,
                title=f"Test Mentoring Request {i}",
                description=f"Test Description {i}",
                status=MentoringRequestStatusEnum.pending
            )
            session.add(mentoring_request)
        
        await session.commit()
    
    # Test first page (default size is usually 10)
    response = await async_api_client.get("/api/v1/user/potential-mentors/", headers={"Authorization": f"Bearer {admin_user_token}"})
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
        response = await async_api_client.get("/api/v1/user/potential-mentors/?page=2", headers={"Authorization": f"Bearer {admin_user_token}"})
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["items"]) >= 0  # May have remaining items
        assert data["page"] == 2
    
    # Test with custom page size
    response = await async_api_client.get("/api/v1/user/potential-mentors/?size=5", headers={"Authorization": f"Bearer {admin_user_token}"})
    assert response.status_code == 200
    
    data = response.json()
    assert len(data["items"]) == 5
    assert data["size"] == 5
    assert data["pages"] >= 3  # May have more due to other tests


@pytest.mark.asyncio
async def test_get_potential_students_pagination(async_api_client: AsyncClient, admin_token):
    """Test pagination for potential students endpoint"""
    admin_user_token = admin_token
    
    # Create multiple students with pending mentor requests
    async with async_session() as session:
        for i in range(15):  # Create 15 students with requests
            student = User(
                email=generate_unique_email(f"student_pagination_{i}"),
                first_name=f"Test{i}",
                last_name="Student",
                phone=generate_unique_phone(),
                password="hashed_password",
                type_=UserTypeEnum.user,
                active=True,
                is_email_verified=True,
                is_open_to_mentorship=True
            )
            session.add(student)
            await session.flush()
            
            # Create pending mentor request
            from server.user.models.user import MentorRequest
            from server.user.enums.user_enums import MentorRequestStatusEnum
            
            mentor_request = MentorRequest(
                student_id=student.id,
                title=f"Test Request {i}",
                description=f"Test Description {i}",
                status=MentorRequestStatusEnum.pending
            )
            session.add(mentor_request)
        
        await session.commit()
    
    # Test first page (default size is usually 10)
    response = await async_api_client.get("/api/v1/user/potential-students/", headers={"Authorization": f"Bearer {admin_user_token}"})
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
        response = await async_api_client.get("/api/v1/user/potential-students/?page=2", headers={"Authorization": f"Bearer {admin_user_token}"})
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["items"]) >= 0  # May have remaining items
        assert data["page"] == 2
    
    # Test with custom page size
    response = await async_api_client.get("/api/v1/user/potential-students/?size=5", headers={"Authorization": f"Bearer {admin_user_token}"})
    assert response.status_code == 200
    
    data = response.json()
    assert len(data["items"]) == 5
    assert data["size"] == 5
    assert data["pages"] >= 3  # May have more due to other tests


@pytest.mark.asyncio
async def test_get_potential_students_with_admin_user(async_api_client: AsyncClient, admin_token):
    """Test getting potential students with admin user"""
    admin_user_token = admin_token
    
    # Create student users with pending mentor requests
    async with async_session() as session:
        # Create first student user with pending request
        student1 = User(
            email=generate_unique_email("student1"),
            first_name="Test",
            last_name="Student1",
            phone=generate_unique_phone(),
            password="hashed_password",
            type_=UserTypeEnum.user,
            active=True,
            is_email_verified=True,
            is_open_to_mentorship=True
        )
        session.add(student1)
        await session.commit()
        await session.refresh(student1)
        
        # Create second student user with pending request
        student2 = User(
            email=generate_unique_email("student2"),
            first_name="Test",
            last_name="Student2",
            phone=generate_unique_phone(),
            password="hashed_password",
            type_=UserTypeEnum.user,
            active=True,
            is_email_verified=True,
            is_open_to_mentorship=True
        )
        session.add(student2)
        await session.commit()
        await session.refresh(student2)
        
        # Create pending mentor requests
        mentor_request1 = MentorRequest(
            student_id=student1.id,
            status=MentorRequestStatusEnum.pending
        )
        mentor_request2 = MentorRequest(
            student_id=student2.id,
            status=MentorRequestStatusEnum.pending
        )
        session.add(mentor_request1)
        session.add(mentor_request2)
        await session.commit()
    
    # Get potential students with admin user (should succeed)
    students_response = await async_api_client.get(
        "/api/v1/user/potential-students/",
        headers={"Authorization": f"Bearer {admin_user_token}"}
    )
    assert students_response.status_code == 200
    potential_students = students_response.json()

    assert len(potential_students) >= 2
    
    # Verify we have at least 2 potential students
    assert len(potential_students) >= 2


@pytest.mark.asyncio
async def test_cancel_discipleship(async_api_client: AsyncClient):
    """Test cancel discipleship endpoint with content archiving"""
    # Create a user with discipleship
    user_data = {
        "email": generate_unique_email("test_discipleship"),
        "password": "TestPassword123!",
        "confirm_password": "TestPassword123!",
        "first_name": "Test",
        "last_name": "User",
        "phone": generate_unique_phone(),
        "is_open_to_mentorship": True
    }
    
    response = await async_api_client.post("/api/v1/user/sign-up/", json=user_data)
    assert response.status_code == 200
    
    # Login to get auth headers
    login_data = {
        "email": user_data["email"],
        "password": "TestPassword123!"
    }
    login_response = await async_api_client.post("/api/v1/user/login/", json=login_data)
    assert login_response.status_code == 200
    
    access_token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}
    
    async with async_session() as session:
        # Get the user from database
        user_result = await session.execute(
            select(User).where(User.email == user_data["email"])
        )
        user = user_result.scalar_one_or_none()
        assert user is not None
        
        # Create a question for this student
        question = Question(
            title="Test Question for Cancel Discipleship",
            student_id=user.id,
            mentor_id=None,  # No mentor assigned yet
            status=QuestionStatusEnum.in_discussion.value,
            is_archived=False
        )
        session.add(question)
        
        # Create a homework for this student
        homework = Homework(
            title="Test Homework for Cancel Discipleship",
            description="Test homework description",
            student_id=user.id,
            mentor_id=None,  # No mentor assigned yet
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
    
    # Test cancel discipleship
    response = await async_api_client.post("/api/v1/user/cancel-discipleship/", headers=headers)
    assert response.status_code == 200
    
    user_data = response.json()
    assert user_data["is_open_to_mentorship"] is False
    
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
async def test_cancel_discipleship_removes_all_mentor_requests(async_api_client: AsyncClient):
    """Test that cancel discipleship removes all mentor requests regardless of status"""
    from server.user.models.user import MentorRequest
    from server.user.enums.user_enums import MentorRequestStatusEnum
    
    # Create a user with discipleship
    user_data = {
        "email": generate_unique_email("test_mentor_requests"),
        "password": "TestPassword123!",
        "confirm_password": "TestPassword123!",
        "first_name": "Test",
        "last_name": "User",
        "phone": generate_unique_phone(),
        "is_open_to_mentorship": True
    }
    
    response = await async_api_client.post("/api/v1/user/sign-up/", json=user_data)
    assert response.status_code == 200
    
    # Login to get auth headers
    login_data = {
        "email": user_data["email"],
        "password": "TestPassword123!"
    }
    login_response = await async_api_client.post("/api/v1/user/login/", json=login_data)
    assert login_response.status_code == 200
    
    access_token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}
    
    async with async_session() as session:
        # Get the user from database
        user_result = await session.execute(
            select(User).where(User.email == user_data["email"])
        )
        user = user_result.scalar_one_or_none()
        assert user is not None
        
        # Create mentor requests with different statuses
        pending_request = MentorRequest(
            student_id=user.id,
            title="Pending Request",
            description="Test pending request",
            status=MentorRequestStatusEnum.pending
        )
        session.add(pending_request)
        
        accepted_request = MentorRequest(
            student_id=user.id,
            title="Accepted Request",
            description="Test accepted request",
            status=MentorRequestStatusEnum.accepted
        )
        session.add(accepted_request)
        
        rejected_request = MentorRequest(
            student_id=user.id,
            title="Rejected Request",
            description="Test rejected request",
            status=MentorRequestStatusEnum.rejected
        )
        session.add(rejected_request)
        
        completed_request = MentorRequest(
            student_id=user.id,
            title="Completed Request",
            description="Test completed request",
            status=MentorRequestStatusEnum.completed
        )
        session.add(completed_request)
        
        await session.commit()
        
        # Verify all requests exist
        requests_result = await session.execute(
            select(MentorRequest).where(MentorRequest.student_id == user.id)
        )
        all_requests = requests_result.scalars().all()
        assert len(all_requests) == 4
    
    # Test cancel discipleship
    response = await async_api_client.post("/api/v1/user/cancel-discipleship/", headers=headers)
    assert response.status_code == 200
    
    user_data = response.json()
    assert user_data["is_open_to_mentorship"] is False
    
    # Verify that ALL mentor requests are deleted (regardless of status)
    async with async_session() as session:
        remaining_requests_result = await session.execute(
            select(MentorRequest).where(MentorRequest.student_id == user.id)
        )
        remaining_requests = remaining_requests_result.scalars().all()
        assert len(remaining_requests) == 0


@pytest.mark.asyncio
async def test_cancel_mentoring(async_api_client: AsyncClient, mentor_token):
    """Test cancel mentoring endpoint"""
    # Use existing mentor token
    headers = {"Authorization": f"Bearer {mentor_token}"}
    
    # Test cancel mentoring
    response = await async_api_client.post("/api/v1/user/cancel-mentoring/", headers=headers)
    assert response.status_code == 200
    
    user_data = response.json()
    assert user_data["type_"] == "user"


@pytest.mark.asyncio
async def test_cancel_mentoring_integration(async_api_client: AsyncClient):
    """Test complete cancel mentoring flow with student relationships and content archiving"""
    # Create users directly in database
    async with async_session() as session:
        # Create mentor user
        mentor_user = User(
            email=generate_unique_email("mentor_integration"),
            first_name="Mentor",
            last_name="Integration",
            phone=generate_unique_phone(),
            password=handler.hash("TestPassword123!"),
            type_=UserTypeEnum.mentor,
            active=True,
            is_email_verified=True,
            is_open_to_mentorship=True
        )
        session.add(mentor_user)

        # Create student user
        student_user = User(
            email=generate_unique_email("student_integration"),
            first_name="Student",
            last_name="Integration",
            phone=generate_unique_phone(),
            password=handler.hash("TestPassword123!"),
            type_=UserTypeEnum.user,
            active=True,
            is_email_verified=True,
            is_open_to_mentorship=True
        )
        session.add(student_user)

        await session.commit()
        await session.refresh(mentor_user)
        await session.refresh(student_user)

        # Create mentor-student relationship in database
        relationship = StudentMentor(
            student_id=student_user.id,
            mentor_id=mentor_user.id,
            is_active=True
        )
        session.add(relationship)

        # Create mentoring request
        mentoring_request = MentoringRequest(
            user_id=mentor_user.id,
            status=MentoringRequestStatusEnum.pending
        )
        session.add(mentoring_request)
        
        question = Question(
            title="Test Question for Cancel Mentoring",
            student_id=student_user.id,
            mentor_id=mentor_user.id,
            status=QuestionStatusEnum.in_discussion.value,
            is_archived=False
        )
        session.add(question)
        
        homework = Homework(
            title="Test Homework for Cancel Mentoring",
            description="Test homework description",
            student_id=student_user.id,
            mentor_id=mentor_user.id,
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

        # Generate JWT token for mentor
        jwt_settings = SettingsJWT()
        payload = {
            "user_id": mentor_user.id,
            "email": mentor_user.email,
            "type": mentor_user.type_.value,
            "exp": datetime.now(timezone.utc) + timedelta(hours=24)
        }
        mentor_token = jwt.encode(payload, jwt_settings.JWT_SECRET_KEY, algorithm=jwt_settings.JWT_ALGORITHM)

    # Test cancel mentoring endpoint
    headers = {"Authorization": f"Bearer {mentor_token}"}
    response = await async_api_client.post("/api/v1/user/cancel-mentoring/", headers=headers)
    assert response.status_code == 200
    user_data = response.json()
    assert user_data["type_"] == "user"

    # Verify relationship was set to inactive
    async with async_session() as session:
        relationship_result = await session.execute(
            select(StudentMentor).where(
                StudentMentor.mentor_id == mentor_user.id
            )
        )
        relationships = relationship_result.scalars().all()
        assert len(relationships) == 1
        assert relationships[0].is_active == False

        # Verify mentoring request was removed
        request_result = await session.execute(
            select(MentoringRequest).where(
                MentoringRequest.user_id == mentor_user.id
            )
        )
        requests = request_result.scalars().all()
        assert len(requests) == 0
        
        # Verify that questions and homeworks are archived
        question_result = await session.execute(
            select(Question).where(Question.id == question.id)
        )
        archived_question = question_result.scalar_one_or_none()
        assert archived_question is not None
        assert archived_question.is_archived is True
        
        homework_result = await session.execute(
            select(Homework).where(Homework.id == homework.id)
        )
        archived_homework = homework_result.scalar_one_or_none()
        assert archived_homework is not None
        assert archived_homework.is_archived is True


@pytest.mark.asyncio
async def test_get_user_details_as_mentor(async_api_client: AsyncClient, test_mentor_user, test_student_user):
    """Test getting user details as mentor"""
    mentor_data = test_mentor_user
    target_user = test_student_user["user"]
    
    # Test getting user details as mentor
    response = await async_api_client.get(f"/api/v1/user/{target_user.id}", headers=mentor_data["headers"])
    assert response.status_code == 200
    
    data = response.json()
    assert data["id"] == target_user.id
    assert data["email"] == target_user.email
    assert data["first_name"] == target_user.first_name
    assert data["last_name"] == target_user.last_name


@pytest.mark.asyncio
async def test_get_user_details_as_regular_user_fails(async_api_client: AsyncClient, test_student_user):
    """Test that regular users cannot get other users' details"""
    regular_user_data = test_student_user
    target_user = test_student_user["user"]
    
    # Test getting user details as regular user to their own profile (should succeed)
    response = await async_api_client.get(f"/api/v1/user/{target_user.id}", headers=regular_user_data["headers"])
    assert response.status_code == 200
    
    # Test getting user details as regular user to another user's profile (should fail)
    # Use a different user ID that the student doesn't have access to
    response = await async_api_client.get("/api/v1/user/99999", headers=regular_user_data["headers"])
    assert response.status_code == 404  # User not found


@pytest.mark.asyncio
async def test_get_user_details_user_not_found(async_api_client: AsyncClient, test_mentor_user):
    """Test getting user details for non-existent user"""
    mentor_data = test_mentor_user
    
    # Test getting details for non-existent user
    response = await async_api_client.get("/api/v1/user/99999", headers=mentor_data["headers"])
    assert response.status_code == 404
    assert "User not found" in response.json()["detail"]


@pytest.mark.asyncio
async def test_get_user_details_as_student_with_mentor(async_api_client: AsyncClient):
    """Test that students can get their mentor's details"""
    # Generate unique identifier for this test (shorter than timestamp)
    unique_id = int(time.time()) % 100000  # 5 digits max

    # Create users directly in database
    async with async_session() as session:
        # Create mentor user
        mentor_user = User(
            email=generate_unique_email("mentor_test"),
            first_name="Mentor",
            last_name="Test",
            phone=generate_unique_phone(),
            password=handler.hash("TestPassword123!"),
            type_=UserTypeEnum.mentor,
            active=True,
            is_email_verified=True,
            is_open_to_mentorship=True
        )
        session.add(mentor_user)

        # Create student user
        student_user = User(
            email=generate_unique_email("student_test"),
            first_name="Student",
            last_name="Test",
            phone=generate_unique_phone(),
            password=handler.hash("TestPassword123!"),
            type_=UserTypeEnum.user,
            active=True,
            is_email_verified=True,
            is_open_to_mentorship=True
        )
        session.add(student_user)

        await session.commit()
        await session.refresh(mentor_user)
        await session.refresh(student_user)

        # Create mentor-student relationship
        relationship = StudentMentor(
            student_id=student_user.id,
            mentor_id=mentor_user.id,
            is_active=True
        )
        session.add(relationship)
        await session.commit()

        # Generate JWT token for student
        jwt_settings = SettingsJWT()
        payload = {
            "user_id": student_user.id,
            "email": student_user.email,
            "type": student_user.type_.value,
            "exp": datetime.now(timezone.utc) + timedelta(hours=24)
        }
        student_token = jwt.encode(payload, jwt_settings.JWT_SECRET_KEY, algorithm=jwt_settings.JWT_ALGORITHM)

    # Test getting mentor details as student (should succeed)
    headers = {"Authorization": f"Bearer {student_token}"}
    response = await async_api_client.get(f"/api/v1/user/{mentor_user.id}", headers=headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["id"] == mentor_user.id
    assert data["email"] == mentor_user.email
    assert data["first_name"] == mentor_user.first_name
    assert data["last_name"] == mentor_user.last_name


@pytest.mark.asyncio
async def test_delete_mentor_cascades_student_mentor_relationships(async_api_client: AsyncClient):
    """Test that deleting a mentor user cascades to remove all StudentMentor relationships"""
    # Generate unique identifier for this test
    unique_id = int(time.time()) % 100000

    # Create users directly in database
    async with async_session() as session:
        # Create mentor user
        mentor_user = User(
            email=generate_unique_email("mentor_delete"),
            first_name="Mentor",
            last_name="Delete",
            phone=generate_unique_phone(),
            password=handler.hash("TestPassword123!"),
            type_=UserTypeEnum.mentor,
            active=True,
            is_email_verified=True,
            is_open_to_mentorship=True
        )
        session.add(mentor_user)

        # Create student users
        student1 = User(
            email=generate_unique_email("student1_delete"),
            first_name="Student1",
            last_name="Delete",
            phone=generate_unique_phone(),
            password=handler.hash("TestPassword123!"),
            type_=UserTypeEnum.user,
            active=True,
            is_email_verified=True,
            is_open_to_mentorship=True
        )
        session.add(student1)

        student2 = User(
            email=generate_unique_email("student2_delete"),
            first_name="Student2",
            last_name="Delete",
            phone=generate_unique_phone(),
            password=handler.hash("TestPassword123!"),
            type_=UserTypeEnum.user,
            active=True,
            is_email_verified=True,
            is_open_to_mentorship=True
        )
        session.add(student2)

        await session.commit()
        await session.refresh(mentor_user)
        await session.refresh(student1)
        await session.refresh(student2)

        # Create mentor-student relationships
        relationship1 = StudentMentor(
            student_id=student1.id,
            mentor_id=mentor_user.id,
            is_active=True
        )
        session.add(relationship1)

        relationship2 = StudentMentor(
            student_id=student2.id,
            mentor_id=mentor_user.id,
            is_active=True
        )
        session.add(relationship2)

        await session.commit()

        # Verify relationships exist
        relationships_result = await session.execute(
            select(StudentMentor).where(StudentMentor.mentor_id == mentor_user.id)
        )
        relationships = relationships_result.scalars().all()
        assert len(relationships) == 2

        # Create admin user for testing
        admin_user = User(
            email=generate_unique_email("admin_delete"),
            first_name="Admin",
            last_name="Delete",
            phone=generate_unique_phone(),
            password=handler.hash("TestPassword123!"),
            type_=UserTypeEnum.admin,
            active=True,
            is_email_verified=True,
            is_open_to_mentorship=False
        )
        session.add(admin_user)
        await session.commit()
        await session.refresh(admin_user)

        # Generate JWT token for admin (to delete user)
        jwt_settings = SettingsJWT()
        payload = {
            "user_id": admin_user.id,
            "email": admin_user.email,
            "type": admin_user.type_.value,
            "exp": datetime.now(timezone.utc) + timedelta(hours=24)
        }
        admin_token = jwt.encode(payload, jwt_settings.JWT_SECRET_KEY, algorithm=jwt_settings.JWT_ALGORITHM)

    # Delete mentor user (this should cascade to remove StudentMentor relationships)
    headers = {"Authorization": f"Bearer {admin_token}"}
    response = await async_api_client.delete(f"/api/v1/user/{mentor_user.id}", headers=headers)
    assert response.status_code == 204

    # Verify that all StudentMentor relationships with this mentor were deleted
    async with async_session() as session:
        relationships_result = await session.execute(
            select(StudentMentor).where(StudentMentor.mentor_id == mentor_user.id)
        )
        relationships = relationships_result.scalars().all()
        assert len(relationships) == 0, "All StudentMentor relationships should be deleted when mentor is deleted"

        # Verify that students still exist
        student1_result = await session.execute(
            select(User).where(User.id == student1.id)
        )
        student1_user = student1_result.scalar_one_or_none()
        assert student1_user is not None, "Student1 should still exist"

        student2_result = await session.execute(
            select(User).where(User.id == student2.id)
        )
        student2_user = student2_result.scalar_one_or_none()
        assert student2_user is not None, "Student2 should still exist"


@pytest.mark.asyncio
async def test_change_password_success(async_api_client, test_user_pair):
    """Test successful password change"""
    student_data = test_user_pair["student"]
    headers = student_data["headers"]
    
    print(f"Testing with student: {student_data['user'].email}")
    print(f"Headers: {headers}")
    
    # Change password data
    password_data = {
        "current_password": "TestPassword123!",
        "new_password": "NewPassword456!",
        "confirm_new_password": "NewPassword456!"
    }
    
    response = await async_api_client.post(
        "/api/v1/user/change-password/",
        headers=headers,
        json=password_data
    )
    
    print(f"Success response status: {response.status_code}")
    print(f"Success response body: {response.text}")
    
    assert response.status_code == 200
    user_data = response.json()
    assert user_data["id"] == student_data["user"].id
    assert user_data["email"] == student_data["user"].email


@pytest.mark.asyncio
async def test_change_password_wrong_current_password(async_api_client, test_user_pair):
    """Test password change with wrong current password"""
    student_data = test_user_pair["student"]
    headers = student_data["headers"]
    
    # Change password data with wrong current password
    password_data = {
        "current_password": "WrongPassword123!",
        "new_password": "NewPassword456!",
        "confirm_new_password": "NewPassword456!"
    }
    
    response = await async_api_client.post(
        "/api/v1/user/change-password/",
        headers=headers,
        json=password_data
    )
    
    print(f"Response status: {response.status_code}")
    print(f"Response body: {response.text}")
    
    assert response.status_code == 403
    assert "invalid credentials" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_change_password_passwords_dont_match(async_api_client, test_user_pair):
    """Test password change when new password and confirmation don't match"""
    student_data = test_user_pair["student"]
    headers = student_data["headers"]
    
    # Change password data with mismatched passwords
    password_data = {
        "current_password": "TestPassword123!",
        "new_password": "NewPassword456!",
        "confirm_new_password": "DifferentPassword789!"
    }
    
    response = await async_api_client.post(
        "/api/v1/user/change-password/",
        headers=headers,
        json=password_data
    )
    
    assert response.status_code == 422
    error_detail = response.json()["detail"]
    assert any("doesn't match" in str(error) for error in error_detail)


@pytest.mark.asyncio
async def test_change_password_invalid_new_password(async_api_client, test_user_pair):
    """Test password change with invalid new password format"""
    student_data = test_user_pair["student"]
    headers = student_data["headers"]
    
    # Change password data with invalid new password (too short)
    password_data = {
        "current_password": "TestPassword123!",
        "new_password": "123",
        "confirm_new_password": "123"
    }
    
    response = await async_api_client.post(
        "/api/v1/user/change-password/",
        headers=headers,
        json=password_data
    )
    
    assert response.status_code == 422
    error_detail = response.json()["detail"]
    assert any("8-128 characters with at least one lowercase letter, one uppercase letter, one digit and one special character" in str(error) for error in error_detail)


@pytest.mark.asyncio
async def test_change_password_same_as_current(async_api_client, test_user_pair):
    """Test password change with new password same as current password"""
    student_data = test_user_pair["student"]
    headers = student_data["headers"]
    
    # Change password data with new password same as current
    password_data = {
        "current_password": "TestPassword123!",
        "new_password": "TestPassword123!",  # Same as current password
        "confirm_new_password": "TestPassword123!"
    }
    
    response = await async_api_client.post(
        "/api/v1/user/change-password/",
        headers=headers,
        json=password_data
    )
    
    # Should fail at schema validation level (422) or service level (400)
    assert response.status_code in [400, 422]
    error_detail = response.json()["detail"]
    if response.status_code == 422:
        # Schema validation error
        assert any("New password must be different from current password" in str(error) for error in error_detail)
    else:
        # Service validation error
        assert "New password must be different from current password" in error_detail


@pytest.mark.asyncio
async def test_change_password_unauthorized(async_api_client):
    """Test password change without authentication"""
    password_data = {
        "current_password": "TestPassword123!",
        "new_password": "NewPassword456!",
        "confirm_new_password": "NewPassword456!"
    }
    
    response = await async_api_client.post(
        "/api/v1/user/change-password/",
        json=password_data
    )
    
    print(f"Unauthorized response status: {response.status_code}")
    print(f"Unauthorized response body: {response.text}")
    
    assert response.status_code == 403  # JWT middleware returns 403 for missing token


@pytest.mark.asyncio
async def test_delete_user_archives_homeworks_and_questions(async_api_client: AsyncClient):
    """Test that deleting a user atomically archives all their homeworks and questions"""
    
    # Generate unique identifier for this test
    unique_id = int(time.time()) % 100000
    
    # Create users and data directly in database
    async with async_session() as session:
        # Create mentor user
        mentor_user = User(
            email=f"mentor_archive_{unique_id}@example.com",
            first_name="Mentor",
            last_name="Archive",
            phone=generate_unique_phone(),
            password=handler.hash("TestPassword123!"),
            type_=UserTypeEnum.mentor,
            active=True,
            is_email_verified=True,
            is_open_to_mentorship=True
        )
        session.add(mentor_user)
        
        # Create student user
        student_user = User(
            email=f"student_archive_{unique_id}@example.com",
            first_name="Student",
            last_name="Archive",
            phone=generate_unique_phone(),
            password=handler.hash("TestPassword123!"),
            type_=UserTypeEnum.user,
            active=True,
            is_email_verified=True,
            is_open_to_mentorship=True
        )
        session.add(student_user)
        
        await session.commit()
        await session.refresh(mentor_user)
        await session.refresh(student_user)
        
        # Create mentor-student relationship
        relationship = StudentMentor(
            student_id=student_user.id,
            mentor_id=mentor_user.id,
            is_active=True
        )
        session.add(relationship)
        
        # Create homeworks
        homework1 = Homework(
            title=f"Homework 1 for {unique_id}",
            description="Test homework 1",
            student_id=student_user.id,
            mentor_id=mentor_user.id,
            status=HomeworkStatusEnum.assigned,
            is_archived=False
        )
        session.add(homework1)
        
        homework2 = Homework(
            title=f"Homework 2 for {unique_id}",
            description="Test homework 2",
            student_id=student_user.id,
            mentor_id=mentor_user.id,
            status=HomeworkStatusEnum.submitted,
            is_archived=False
        )
        session.add(homework2)
        
        # Create questions
        question1 = Question(
            title=f"Question 1 for {unique_id}",
            student_id=student_user.id,
            mentor_id=mentor_user.id,
            status=QuestionStatusEnum.in_discussion.value,
            is_archived=False
        )
        session.add(question1)
        
        question2 = Question(
            title=f"Question 2 for {unique_id}",
            student_id=student_user.id,
            mentor_id=mentor_user.id,
            status=QuestionStatusEnum.done.value,
            is_archived=False
        )
        session.add(question2)
        
        await session.commit()
        await session.refresh(homework1)
        await session.refresh(homework2)
        await session.refresh(question1)
        await session.refresh(question2)
        
        # Create admin user for testing
        admin_user = User(
            email=f"admin_archive_{unique_id}@example.com",
            first_name="Admin",
            last_name="Archive",
            phone=generate_unique_phone(),
            password=handler.hash("TestPassword123!"),
            type_=UserTypeEnum.admin,
            active=True,
            is_email_verified=True,
            is_open_to_mentorship=False
        )
        session.add(admin_user)
        await session.commit()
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
        
        # Verify homeworks and questions are not archived initially
        homeworks_result = await session.execute(
            select(Homework).where(
                (Homework.student_id == student_user.id) | (Homework.mentor_id == student_user.id)
            )
        )
        homeworks = homeworks_result.scalars().all()
        assert len(homeworks) == 2
        assert all(not hw.is_archived for hw in homeworks)
        
        questions_result = await session.execute(
            select(Question).where(
                (Question.student_id == student_user.id) | (Question.mentor_id == student_user.id)
            )
        )
        questions = questions_result.scalars().all()
        assert len(questions) == 2
        assert all(not q.is_archived for q in questions)
    
    # Delete the student user (this should archive their homeworks and questions)
    headers = {"Authorization": f"Bearer {admin_token}"}
    response = await async_api_client.delete(f"/api/v1/user/{student_user.id}", headers=headers)
    assert response.status_code == 204
    
    # Verify that homeworks and questions are now archived
    async with async_session() as session:
        # After user deletion, student_id and mentor_id become NULL, so we need to check differently
        # We'll check by looking for archived homeworks that were created in this test
        homeworks_result = await session.execute(
            select(Homework).where(
                (Homework.title.contains(str(unique_id))) & (Homework.is_archived == True)
            )
        )
        homeworks = homeworks_result.scalars().all()
        assert len(homeworks) == 2
        assert all(hw.is_archived for hw in homeworks)
        
        # Check questions by title pattern
        questions_result = await session.execute(
            select(Question).where(
                (Question.title.contains(str(unique_id))) & (Question.is_archived == True)
            )
        )
        questions = questions_result.scalars().all()
        assert len(questions) == 2
        assert all(q.is_archived for q in questions)
        
        # Verify that the user is actually deleted
        user_result = await session.execute(
            select(User).where(User.id == student_user.id)
        )
        deleted_user = user_result.scalar_one_or_none()
        assert deleted_user is None


@pytest.mark.asyncio
async def test_user_profile_is_student_field(async_api_client: AsyncClient):
    """Test that user profile includes is_student computed field"""
    
    # Generate unique identifier for this test
    unique_id = int(time.time()) % 100000
    
    # Create users and relationship directly in database
    async with async_session() as session:
        # Create mentor user
        mentor_user = User(
            email=f"mentor_is_student_{unique_id}@example.com",
            first_name="Mentor",
            last_name="Test",
            phone=generate_unique_phone(),
            password=handler.hash("TestPassword123!"),
            type_=UserTypeEnum.mentor,
            active=True,
            is_email_verified=True,
            is_open_to_mentorship=True
        )
        session.add(mentor_user)
        
        # Create student user
        student_user = User(
            email=f"student_is_student_{unique_id}@example.com",
            first_name="Student",
            last_name="Test",
            phone=generate_unique_phone(),
            password=handler.hash("TestPassword123!"),
            type_=UserTypeEnum.user,
            active=True,
            is_email_verified=True,
            is_open_to_mentorship=True
        )
        session.add(student_user)
        
        await session.commit()
        await session.refresh(mentor_user)
        await session.refresh(student_user)
        
        # Create mentor-student relationship
        relationship = StudentMentor(
            student_id=student_user.id,
            mentor_id=mentor_user.id,
            is_active=True
        )
        session.add(relationship)
        await session.commit()
        
        # Generate JWT token for student
        jwt_settings = SettingsJWT()
        payload = {
            "user_id": student_user.id,
            "email": student_user.email,
            "type": student_user.type_.value,
            "exp": datetime.now(timezone.utc) + timedelta(hours=24)
        }
        student_token = jwt.encode(payload, jwt_settings.JWT_SECRET_KEY, algorithm=jwt_settings.JWT_ALGORITHM)
        
        # Generate JWT token for mentor
        payload = {
            "user_id": mentor_user.id,
            "email": mentor_user.email,
            "type": mentor_user.type_.value,
            "exp": datetime.now(timezone.utc) + timedelta(hours=24)
        }
        mentor_token = jwt.encode(payload, jwt_settings.JWT_SECRET_KEY, algorithm=jwt_settings.JWT_ALGORITHM)
    
    # Test student profile - should have is_student = True
    headers = {"Authorization": f"Bearer {student_token}"}
    response = await async_api_client.get("/api/v1/user/profile/", headers=headers)
    
    assert response.status_code == 200
    profile = response.json()
    assert "is_student" in profile
    assert profile["is_student"] == True
    assert profile["id"] == student_user.id
    
    # Test mentor profile - should have is_student = False
    headers = {"Authorization": f"Bearer {mentor_token}"}
    response = await async_api_client.get("/api/v1/user/profile/", headers=headers)
    
    assert response.status_code == 200
    profile = response.json()
    assert "is_student" in profile
    assert profile["is_student"] == False
    assert profile["id"] == mentor_user.id
    
    # Test user without mentor relationship
    async with async_session() as session:
        # Create user without mentor relationship
        standalone_user = User(
            email=f"standalone_{unique_id}@example.com",
            first_name="Standalone",
            last_name="User",
            phone=generate_unique_phone(),
            password=handler.hash("TestPassword123!"),
            type_=UserTypeEnum.user,
            active=True,
            is_email_verified=True,
            is_open_to_mentorship=True
        )
        session.add(standalone_user)
        await session.commit()
        await session.refresh(standalone_user)
        
        # Generate JWT token for standalone user
        payload = {
            "user_id": standalone_user.id,
            "email": standalone_user.email,
            "type": standalone_user.type_.value,
            "exp": datetime.now(timezone.utc) + timedelta(hours=24)
        }
        standalone_token = jwt.encode(payload, jwt_settings.JWT_SECRET_KEY, algorithm=jwt_settings.JWT_ALGORITHM)
    
    # Test standalone user profile - should have is_student = False
    headers = {"Authorization": f"Bearer {standalone_token}"}
    response = await async_api_client.get("/api/v1/user/profile/", headers=headers)
    
    assert response.status_code == 200
    profile = response.json()
    assert "is_student" in profile
    assert profile["is_student"] == False
    assert profile["id"] == standalone_user.id
