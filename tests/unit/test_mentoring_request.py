import pytest
from httpx import AsyncClient
from server.user.enums.user_enums import MentoringRequestStatusEnum, UserTypeEnum
from sqlalchemy import select
from server.core.postgres.setup_db import async_session
from server.user.models.user import MentoringRequest


async def cleanup_user_mentoring_requests(async_api_client, headers):
    """Clean up any existing mentoring requests for the user"""
    try:
        print("Getting user profile...")
        profile_response = await async_api_client.get("/api/v1/user/profile/", headers=headers)
        print(f"Profile response: {profile_response.status_code}")
        
        if profile_response.status_code == 200:
            user_id = profile_response.json()["id"]
            print(f"User ID: {user_id}")
            
            async with async_session() as session:
                existing_requests = await session.execute(
                    select(MentoringRequest).where(MentoringRequest.user_id == user_id)
                )
                requests = existing_requests.scalars().all()
                print(f"Found {len(requests)} existing requests for user {user_id}")
                for request in requests:
                    print(f"Deleting request {request.id} with status {request.status}")
                    await session.delete(request)
                await session.commit()
                print(f"Cleaned up {len(requests)} requests")
        else:
            print(f"Failed to get user profile: {profile_response.text}")
    except Exception as e:
        print(f"Error during cleanup: {e}")


@pytest.mark.asyncio
async def test_get_mentoring_requests_unauthorized(async_api_client: AsyncClient):
    """Test getting mentoring requests without authentication"""
    response = await async_api_client.get("/api/v1/mentoring-requests/")
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_create_mentoring_request(student_without_mentor, async_api_client: AsyncClient):
    """Test creating a mentoring request as a regular user"""
    headers = {"Authorization": f"Bearer {student_without_mentor}"}
    
    # Clean up any existing mentoring requests for this user
    await cleanup_user_mentoring_requests(async_api_client, headers)
    
    # First, set is_open_to_be_mentor to True
    update_response = await async_api_client.patch(
        "/api/v1/user/mentor-participation/",
        headers=headers,
        json={"is_open_to_be_mentor": True}
    )
    assert update_response.status_code == 200
    
    response = await async_api_client.post(
        "/api/v1/mentoring-requests/",
        headers=headers,
        json={
            "title": "I want to become a mentor",
            "description": "I have experience in teaching and want to help others",
            "church_link": "https://example.com/church",
            "biography": "I am a dedicated teacher with 5 years of experience"
        }
    )
    
    if response.status_code != 200:
        print(f"Create failed: {response.status_code} - {response.text}")
    
    assert response.status_code == 200
    
    data = response.json()
    assert data["title"] == "I want to become a mentor"
    assert data["description"] == "I have experience in teaching and want to help others"
    assert data["church_link"] == "https://example.com/church"
    assert data["biography"] == "I am a dedicated teacher with 5 years of experience"
    assert data["status"] == MentoringRequestStatusEnum.pending.value
    assert "id" in data
    assert "uid" in data


@pytest.mark.asyncio
async def test_create_mentoring_request_missing_required_fields(student_without_mentor, async_api_client: AsyncClient):
    """Test creating a mentoring request with missing required fields"""
    headers = {"Authorization": f"Bearer {student_without_mentor}"}
    
    # Missing biography (now required)
    response = await async_api_client.post(
        "/api/v1/mentoring-requests/",
        headers=headers,
        json={
            "title": "I want to become a mentor",
            "description": "I have experience in teaching"
        }
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_mentoring_request_without_is_open_to_be_mentor(student_without_mentor, async_api_client: AsyncClient):
    """Test creating a mentoring request when user has not set is_open_to_be_mentor to True"""
    headers = {"Authorization": f"Bearer {student_without_mentor}"}
    
    # Clean up any existing mentoring requests for this user
    await cleanup_user_mentoring_requests(async_api_client, headers)
    
    # First, ensure is_open_to_be_mentor is False
    update_response = await async_api_client.patch(
        "/api/v1/user/mentor-participation/",
        headers=headers,
        json={"is_open_to_be_mentor": False}
    )
    assert update_response.status_code == 200
    
    response = await async_api_client.post(
        "/api/v1/mentoring-requests/",
        headers=headers,
        json={
            "title": "I want to become a mentor",
            "description": "I have experience in teaching and want to help others",
            "church_link": "https://example.com/church",
            "biography": "I am a dedicated teacher with 5 years of experience"
        }
    )
    
    assert response.status_code == 400
    assert "User must set is_open_to_be_mentor to True before creating a mentoring request" in response.json()["detail"]


@pytest.mark.asyncio
async def test_create_mentoring_request_with_is_open_to_be_mentor(student_without_mentor, async_api_client: AsyncClient):
    """Test creating a mentoring request when user has set is_open_to_be_mentor to True"""
    headers = {"Authorization": f"Bearer {student_without_mentor}"}
    
    # Clean up any existing mentoring requests for this user
    await cleanup_user_mentoring_requests(async_api_client, headers)
    
    # First, set is_open_to_be_mentor to True
    update_response = await async_api_client.patch(
        "/api/v1/user/mentor-participation/",
        headers=headers,
        json={"is_open_to_be_mentor": True}
    )
    assert update_response.status_code == 200
    
    # Now try to create mentoring request
    response = await async_api_client.post(
        "/api/v1/mentoring-requests/",
        headers=headers,
        json={
            "title": "I want to become a mentor",
            "description": "I have experience in teaching and want to help others",
            "church_link": "https://example.com/church",
            "biography": "I am a dedicated teacher with 5 years of experience"
        }
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "I want to become a mentor"
    assert data["status"] == MentoringRequestStatusEnum.pending.value


@pytest.mark.asyncio
async def test_get_my_mentoring_requests(student_without_mentor, async_api_client: AsyncClient):
    """Test getting current user's mentoring requests"""
    headers = {"Authorization": f"Bearer {student_without_mentor}"}
    
    # Clean up any existing mentoring requests for this user
    await cleanup_user_mentoring_requests(async_api_client, headers)
    
    # First, set is_open_to_be_mentor to True
    update_response = await async_api_client.patch(
        "/api/v1/user/mentor-participation/",
        headers=headers,
        json={"is_open_to_be_mentor": True}
    )
    assert update_response.status_code == 200
    
    # First create a request
    await async_api_client.post(
        "/api/v1/mentoring-requests/",
        headers=headers,
        json={
            "title": "Test Request",
            "description": "I need help",
            "biography": "I am a test user with teaching experience"
        }
    )
    
    # Get my requests
    response = await async_api_client.get(
        "/api/v1/mentoring-requests/?page=1&size=10",
        headers=headers
    )
    assert response.status_code == 200
    
    data = response.json()
    assert "items" in data
    assert len(data["items"]) >= 1
    
    # Check that the request belongs to the user
    request = data["items"][0]
    assert request["title"] == "Test Request"
    assert request["description"] == "I need help"
    assert request["status"] == MentoringRequestStatusEnum.pending.value


@pytest.mark.asyncio
async def test_get_specific_mentoring_request(student_without_mentor, async_api_client: AsyncClient):
    """Test getting a specific mentoring request"""
    headers = {"Authorization": f"Bearer {student_without_mentor}"}
    
    # Clean up any existing mentoring requests for this user
    await cleanup_user_mentoring_requests(async_api_client, headers)
    
    # First, set is_open_to_be_mentor to True
    update_response = await async_api_client.patch(
        "/api/v1/user/mentor-participation/",
        headers=headers,
        json={"is_open_to_be_mentor": True}
    )
    assert update_response.status_code == 200
    
    # Create a request
    create_response = await async_api_client.post(
        "/api/v1/mentoring-requests/",
        headers=headers,
        json={
            "title": "Specific Request",
            "description": "This is a specific request",
            "biography": "I am a specific user with teaching experience"
        }
    )
    request_id = create_response.json()["id"]
    
    # Get the specific request
    response = await async_api_client.get(
        f"/api/v1/mentoring-requests/{request_id}",
        headers=headers
    )
    assert response.status_code == 200
    
    data = response.json()
    assert data["id"] == request_id
    assert data["title"] == "Specific Request"
    assert data["description"] == "This is a specific request"


@pytest.mark.asyncio
async def test_get_other_user_mentoring_request(student_without_mentor, another_user_token, async_api_client: AsyncClient):
    """Test that user cannot get another user's mentoring request"""
    user_headers = {"Authorization": f"Bearer {student_without_mentor}"}
    another_user_headers = {"Authorization": f"Bearer {another_user_token}"}
    
    # Clean up any existing mentoring requests for both users
    await cleanup_user_mentoring_requests(async_api_client, user_headers)
    await cleanup_user_mentoring_requests(async_api_client, another_user_headers)
    
    # First, set is_open_to_be_mentor to True for another user
    update_response = await async_api_client.patch(
        "/api/v1/user/mentor-participation/",
        headers=another_user_headers,
        json={"is_open_to_be_mentor": True}
    )
    assert update_response.status_code == 200
    
    # Create a request as another user
    create_response = await async_api_client.post(
        "/api/v1/mentoring-requests/",
        headers=another_user_headers,
        json={
            "title": "Another User Request",
            "description": "This is another user's request",
            "biography": "I am another user with teaching experience"
        }
    )
    request_id = create_response.json()["id"]
    
    # Try to get it as first user
    response = await async_api_client.get(
        f"/api/v1/mentoring-requests/{request_id}",
        headers=user_headers
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_mentoring_request(student_without_mentor, async_api_client: AsyncClient):
    """Test updating a mentoring request"""
    headers = {"Authorization": f"Bearer {student_without_mentor}"}
    
    # Clean up any existing mentoring requests for this user
    await cleanup_user_mentoring_requests(async_api_client, headers)
    
    # First, set is_open_to_be_mentor to True
    update_response = await async_api_client.patch(
        "/api/v1/user/mentor-participation/",
        headers=headers,
        json={"is_open_to_be_mentor": True}
    )
    assert update_response.status_code == 200
    
    # Create a request
    create_response = await async_api_client.post(
        "/api/v1/mentoring-requests/",
        headers=headers,
        json={
            "title": "Original Title",
            "description": "Original description",
            "biography": "I am a user with original teaching experience"
        }
    )
    request_id = create_response.json()["id"]
    
    assert create_response.json()["status"] == MentoringRequestStatusEnum.pending.value
    
    # Update the request
    response = await async_api_client.put(
        f"/api/v1/mentoring-requests/{request_id}",
        headers=headers,
        json={
            "title": "Updated Title",
            "description": "Updated description",
            "church_link": "https://updated-church.com"
        }
    )
    
    if response.status_code != 200:
        print(f"Update failed: {response.status_code} - {response.text}")
    
    assert response.status_code == 200
    
    data = response.json()
    assert data["title"] == "Updated Title"
    assert data["description"] == "Updated description"
    assert data["church_link"] == "https://updated-church.com"


@pytest.mark.asyncio
async def test_update_approved_mentoring_request(student_without_mentor, admin_token, async_api_client: AsyncClient):
    """Test that user cannot update an approved mentoring request"""
    user_headers = {"Authorization": f"Bearer {student_without_mentor}"}
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    
    # Clean up any existing mentoring requests for this user
    await cleanup_user_mentoring_requests(async_api_client, user_headers)
    
    # First, set is_open_to_be_mentor to True
    update_response = await async_api_client.patch(
        "/api/v1/user/mentor-participation/",
        headers=user_headers,
        json={"is_open_to_be_mentor": True}
    )
    assert update_response.status_code == 200
    
    # Create a request
    create_response = await async_api_client.post(
        "/api/v1/mentoring-requests/",
        headers=user_headers,
        json={
            "title": "Test Request",
            "description": "Test description",
            "biography": "I am a test user with teaching experience"
        }
    )
    assert create_response.json()['status'] == MentoringRequestStatusEnum.pending.value
    request_id = create_response.json()["id"]

    # Approve the request as admin
    response = await async_api_client.post(
        f"/api/v1/mentoring-requests/{request_id}/approve",
        headers=admin_headers
    )
    assert response.status_code == 200
    assert response.json()['status'] == "approved"

    
    # Try to update the approved request
    response = await async_api_client.put(
        f"/api/v1/mentoring-requests/{request_id}",
        headers=user_headers,
        json={
            "title": "Updated Title",
            "description": "Updated description"
        }
    )
    assert response.status_code == 400
    assert "Cannot update request that is not pending" in response.json()["detail"]


@pytest.mark.asyncio
async def test_delete_mentoring_request(student_without_mentor, async_api_client: AsyncClient):
    """Test deleting a mentoring request"""
    headers = {"Authorization": f"Bearer {student_without_mentor}"}
    
    # Clean up any existing mentoring requests for this user
    await cleanup_user_mentoring_requests(async_api_client, headers)
    
    # First, set is_open_to_be_mentor to True
    update_response = await async_api_client.patch(
        "/api/v1/user/mentor-participation/",
        headers=headers,
        json={"is_open_to_be_mentor": True}
    )
    assert update_response.status_code == 200
    
    # Create a request
    create_response = await async_api_client.post(
        "/api/v1/mentoring-requests/",
        headers=headers,
        json={
            "title": "To Delete",
            "description": "This will be deleted",
            "biography": "I am a user who wants to be a mentor"
        }
    )
    request_id = create_response.json()["id"]
    
    # Delete the request
    response = await async_api_client.delete(
        f"/api/v1/mentoring-requests/{request_id}",
        headers=headers
    )
    
    if response.status_code != 200:
        print(f"Delete failed: {response.status_code} - {response.text}")
    
    assert response.status_code == 200
    assert response.json()["message"] == "Mentoring request deleted successfully"
    
    # Verify it's deleted
    get_response = await async_api_client.get(
        f"/api/v1/mentoring-requests/{request_id}",
        headers=headers
    )
    assert get_response.status_code == 404


@pytest.mark.asyncio
async def test_delete_approved_mentoring_request(student_without_mentor, admin_token, async_api_client: AsyncClient):
    """Test that user cannot delete an approved mentoring request"""
    user_headers = {"Authorization": f"Bearer {student_without_mentor}"}
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    
    # Clean up any existing mentoring requests for this user
    await cleanup_user_mentoring_requests(async_api_client, user_headers)
    
    # First, set is_open_to_be_mentor to True
    update_response = await async_api_client.patch(
        "/api/v1/user/mentor-participation/",
        headers=user_headers,
        json={"is_open_to_be_mentor": True}
    )
    assert update_response.status_code == 200
    
    # Create a request
    create_response = await async_api_client.post(
        "/api/v1/mentoring-requests/",
        headers=user_headers,
        json={
            "title": "Test Request",
            "description": "Test description",
            "biography": "I am a test user with teaching experience"
        }
    )
    request_id = create_response.json()["id"]
    
    # Approve the request as admin
    await async_api_client.post(
        f"/api/v1/mentoring-requests/{request_id}/approve",
        headers=admin_headers
    )
    
    # Try to delete the approved request
    response = await async_api_client.delete(
        f"/api/v1/mentoring-requests/{request_id}",
        headers=user_headers
    )
    assert response.status_code == 400
    assert "Cannot delete request that is not pending" in response.json()["detail"]


@pytest.mark.asyncio
async def test_admin_get_all_mentoring_requests(admin_token, student_without_mentor, async_api_client: AsyncClient):
    """Test that admin can get all mentoring requests"""
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    user_headers = {"Authorization": f"Bearer {student_without_mentor}"}
    
    # Clean up any existing mentoring requests for this user
    await cleanup_user_mentoring_requests(async_api_client, user_headers)
    
    # First, set is_open_to_be_mentor to True
    update_response = await async_api_client.patch(
        "/api/v1/user/mentor-participation/",
        headers=user_headers,
        json={"is_open_to_be_mentor": True}
    )
    assert update_response.status_code == 200
    
    # Create requests as different users
    await async_api_client.post(
        "/api/v1/mentoring-requests/",
        headers=user_headers,
        json={
            "title": "User Request",
            "description": "User description",
            "biography": "I am a user who wants to be a mentor"
        }
    )
    
    # Get all requests as admin
    response = await async_api_client.get(
        "/api/v1/mentoring-requests/?page=1&size=10",
        headers=admin_headers
    )
    assert response.status_code == 200
    
    data = response.json()
    assert "items" in data
    assert len(data["items"]) >= 1


@pytest.mark.asyncio
async def test_admin_get_specific_mentoring_request(admin_token, student_without_mentor, async_api_client: AsyncClient):
    """Test that admin can get any specific mentoring request"""
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    user_headers = {"Authorization": f"Bearer {student_without_mentor}"}
    
    # Clean up any existing mentoring requests for this user
    await cleanup_user_mentoring_requests(async_api_client, user_headers)
    
    # First, set is_open_to_be_mentor to True
    update_response = await async_api_client.patch(
        "/api/v1/user/mentor-participation/",
        headers=user_headers,
        json={"is_open_to_be_mentor": True}
    )
    assert update_response.status_code == 200
    
    # Create a request as user
    create_response = await async_api_client.post(
        "/api/v1/mentoring-requests/",
        headers=user_headers,
        json={
            "title": "User Request",
            "description": "User description",
            "biography": "I am a user who wants to be a mentor"
        }
    )
    request_id = create_response.json()["id"]
    
    # Get the request as admin
    response = await async_api_client.get(
        f"/api/v1/mentoring-requests/{request_id}",
        headers=admin_headers
    )
    assert response.status_code == 200
    
    data = response.json()
    assert data["id"] == request_id
    assert data["title"] == "User Request"


@pytest.mark.asyncio
async def test_admin_approve_mentoring_request(admin_token, student_without_mentor, async_api_client: AsyncClient):
    """Test that admin can approve a mentoring request"""
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    user_headers = {"Authorization": f"Bearer {student_without_mentor}"}
    
    # Clean up any existing mentoring requests for this user
    await cleanup_user_mentoring_requests(async_api_client, user_headers)
    
    # First, set is_open_to_be_mentor to True
    update_response = await async_api_client.patch(
        "/api/v1/user/mentor-participation/",
        headers=user_headers,
        json={"is_open_to_be_mentor": True}
    )
    assert update_response.status_code == 200
    
    # Create a request as user
    create_response = await async_api_client.post(
        "/api/v1/mentoring-requests/",
        headers=user_headers,
        json={
            "title": "To Approve",
            "description": "This will be approved",
            "biography": "I am a user who wants to be approved as mentor"
        }
    )
    request_id = create_response.json()["id"]
    
    # Approve the request as admin
    response = await async_api_client.post(
        f"/api/v1/mentoring-requests/{request_id}/approve",
        headers=admin_headers,
        json={"admin_notes": "Approved with notes"}
    )
    
    if response.status_code != 200:
        print(f"Approve failed: {response.status_code} - {response.text}")
    
    assert response.status_code == 200
    
    data = response.json()
    assert data["status"] == "approved"
    assert data["admin_notes"] == "Approved with notes"
    
    # Check that user type was changed to mentor
    user_response = await async_api_client.get(
        "/api/v1/user/profile/",
        headers=user_headers
    )
    user_data = user_response.json()
    assert user_data["type_"] == UserTypeEnum.mentor.value


@pytest.mark.asyncio
async def test_admin_reject_mentoring_request(admin_token, student_without_mentor, async_api_client: AsyncClient):
    """Test that admin can reject a mentoring request"""
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    user_headers = {"Authorization": f"Bearer {student_without_mentor}"}
    
    # Clean up any existing mentoring requests for this user
    await cleanup_user_mentoring_requests(async_api_client, user_headers)
    
    # First, set is_open_to_be_mentor to True
    update_response = await async_api_client.patch(
        "/api/v1/user/mentor-participation/",
        headers=user_headers,
        json={"is_open_to_be_mentor": True}
    )
    assert update_response.status_code == 200
    
    # Create a request as user
    create_response = await async_api_client.post(
        "/api/v1/mentoring-requests/",
        headers=user_headers,
        json={
            "title": "To Reject",
            "description": "This will be rejected",
            "biography": "I am a user who wants to be rejected as mentor"
        }
    )
    request_id = create_response.json()["id"]
    
    # Reject the request as admin
    response = await async_api_client.post(
        f"/api/v1/mentoring-requests/{request_id}/reject",
        headers=admin_headers,
        json={"admin_notes": "Rejected with notes"}
    )
    
    if response.status_code != 200:
        print(f"Reject failed: {response.status_code} - {response.text}")
    
    assert response.status_code == 200
    
    data = response.json()
    assert data["status"] == "rejected"
    assert data["admin_notes"] == "Rejected with notes"


@pytest.mark.asyncio
async def test_non_admin_cannot_approve_mentoring_request(student_without_mentor, async_api_client: AsyncClient):
    """Test that non-admin cannot approve a mentoring request"""
    headers = {"Authorization": f"Bearer {student_without_mentor}"}
    
    # Clean up any existing mentoring requests for this user
    await cleanup_user_mentoring_requests(async_api_client, headers)
    
    # First, set is_open_to_be_mentor to True
    update_response = await async_api_client.patch(
        "/api/v1/user/mentor-participation/",
        headers=headers,
        json={"is_open_to_be_mentor": True}
    )
    assert update_response.status_code == 200
    
    # Create a request
    create_response = await async_api_client.post(
        "/api/v1/mentoring-requests/",
        headers=headers,
        json={
            "title": "Test Request",
            "description": "Test description",
            "biography": "I am a test user with teaching experience"
        }
    )
    request_id = create_response.json()["id"]
    
    # Try to approve the request
    response = await async_api_client.post(
        f"/api/v1/mentoring-requests/{request_id}/approve",
        headers=headers
    )
    assert response.status_code == 403
    assert "Admin privileges required" in response.json()["detail"]


@pytest.mark.asyncio
async def test_non_admin_cannot_reject_mentoring_request(student_without_mentor, async_api_client: AsyncClient):
    """Test that non-admin cannot reject a mentoring request"""
    headers = {"Authorization": f"Bearer {student_without_mentor}"}
    
    # Clean up any existing mentoring requests for this user
    await cleanup_user_mentoring_requests(async_api_client, headers)
    
    # First, set is_open_to_be_mentor to True
    update_response = await async_api_client.patch(
        "/api/v1/user/mentor-participation/",
        headers=headers,
        json={"is_open_to_be_mentor": True}
    )
    assert update_response.status_code == 200
    
    # Create a request
    create_response = await async_api_client.post(
        "/api/v1/mentoring-requests/",
        headers=headers,
        json={
            "title": "Test Request",
            "description": "Test description",
            "biography": "I am a test user with teaching experience"
        }
    )
    request_id = create_response.json()["id"]
    
    # Try to reject the request
    response = await async_api_client.post(
        f"/api/v1/mentoring-requests/{request_id}/reject",
        headers=headers
    )
    assert response.status_code == 403
    assert "Admin privileges required" in response.json()["detail"]


@pytest.mark.asyncio
async def test_admin_cannot_approve_already_approved_request(admin_token, student_without_mentor, async_api_client: AsyncClient):
    """Test that admin cannot approve an already approved request"""
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    user_headers = {"Authorization": f"Bearer {student_without_mentor}"}
    
    # Clean up any existing mentoring requests for this user
    await cleanup_user_mentoring_requests(async_api_client, user_headers)
    
    # First, set is_open_to_be_mentor to True
    update_response = await async_api_client.patch(
        "/api/v1/user/mentor-participation/",
        headers=user_headers,
        json={"is_open_to_be_mentor": True}
    )
    assert update_response.status_code == 200
    
    # Create a request as user
    create_response = await async_api_client.post(
        "/api/v1/mentoring-requests/",
        headers=user_headers,
        json={
            "title": "Test Request",
            "description": "Test description",
            "biography": "I am a test user with teaching experience"
        }
    )
    request_id = create_response.json()["id"]
    
    # Approve the request
    await async_api_client.post(
        f"/api/v1/mentoring-requests/{request_id}/approve",
        headers=admin_headers
    )
    
    # Try to approve again
    response = await async_api_client.post(
        f"/api/v1/mentoring-requests/{request_id}/approve",
        headers=admin_headers
    )
    assert response.status_code == 400
    assert "Can only approve pending requests" in response.json()["detail"]


@pytest.mark.asyncio
async def test_admin_cannot_reject_already_rejected_request(admin_token, student_without_mentor, async_api_client: AsyncClient):
    """Test that admin cannot reject an already rejected request"""
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    user_headers = {"Authorization": f"Bearer {student_without_mentor}"}
    
    # Clean up any existing mentoring requests for this user
    await cleanup_user_mentoring_requests(async_api_client, user_headers)
    
    # First, set is_open_to_be_mentor to True
    update_response = await async_api_client.patch(
        "/api/v1/user/mentor-participation/",
        headers=user_headers,
        json={"is_open_to_be_mentor": True}
    )
    assert update_response.status_code == 200
    
    # Create a request as user
    create_response = await async_api_client.post(
        "/api/v1/mentoring-requests/",
        headers=user_headers,
        json={
            "title": "Test Request",
            "description": "Test description",
            "biography": "I am a test user with teaching experience"
        }
    )
    request_id = create_response.json()["id"]
    
    # Reject the request
    await async_api_client.post(
        f"/api/v1/mentoring-requests/{request_id}/reject",
        headers=admin_headers
    )
    
    # Try to reject again
    response = await async_api_client.post(
        f"/api/v1/mentoring-requests/{request_id}/reject",
        headers=admin_headers
    )
    assert response.status_code == 400
    assert "Can only reject pending requests" in response.json()["detail"]


@pytest.mark.asyncio
async def test_filter_mentoring_requests_by_status(admin_token, student_without_mentor, async_api_client: AsyncClient):
    """Test filtering mentoring requests by status"""
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    user_headers = {"Authorization": f"Bearer {student_without_mentor}"}
    
    # Clean up any existing mentoring requests for this user
    await cleanup_user_mentoring_requests(async_api_client, user_headers)
    
    # First, set is_open_to_be_mentor to True
    update_response = await async_api_client.patch(
        "/api/v1/user/mentor-participation/",
        headers=user_headers,
        json={"is_open_to_be_mentor": True}
    )
    assert update_response.status_code == 200
    
    # Create a request as user
    create_response = await async_api_client.post(
        "/api/v1/mentoring-requests/",
        headers=user_headers,
        json={
            "title": "Test Request",
            "description": "Test description",
            "biography": "I am a test user with teaching experience"
        }
    )
    
    request_id = create_response.json()["id"]
    
    # Approve the request
    await async_api_client.post(
        f"/api/v1/mentoring-requests/{request_id}/approve",
        headers=admin_headers
    )
    
    # Filter by approved status as admin
    response = await async_api_client.get(
        "/api/v1/mentoring-requests/?status=approved&page=1&size=10",
        headers=admin_headers
    )
    assert response.status_code == 200
    
    data = response.json()
    assert "items" in data
    assert len(data["items"]) >= 1
    assert all(item["status"] == "approved" for item in data["items"])
    
    # Filter by pending status (should be empty for this user)
    response = await async_api_client.get(
        f"/api/v1/mentoring-requests/?user_id=3&status=pending&page=1&size=10",
        headers=admin_headers
    )
    assert response.status_code == 200
    
    data = response.json()
    assert "items" in data
    # Should be empty since we approved the only pending request for this user
    assert len(data["items"]) == 0
