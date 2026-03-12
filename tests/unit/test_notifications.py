import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_notifications_empty(async_api_client: AsyncClient, base_user_token):
    """Test getting notifications when user has no notifications"""
    response = await async_api_client.get(
        "/api/v1/notifications/",
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    assert response.status_code == 200
    
    data = response.json()
    assert "items" in data
    assert isinstance(data["items"], list)
    assert len(data["items"]) == 0


@pytest.mark.asyncio
async def test_create_notification(async_api_client: AsyncClient, base_user_token):
    """Test creating a new notification"""
    notification_data = {
        "title": "Test Notification",
        "message": "This is a test notification message",
        "is_read": False,
        "is_active": True
    }
    
    response = await async_api_client.post(
        "/api/v1/notifications/",
        json=notification_data,
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    assert response.status_code == 200
    
    data = response.json()
    assert "id" in data
    assert "uid" in data
    assert data["title"] == "Test Notification"
    assert data["message"] == "This is a test notification message"
    assert data["is_read"] is False
    assert data["is_active"] is True
    assert "created_at" in data
    assert "updated_on" in data


@pytest.mark.asyncio
async def test_get_notifications_with_data(async_api_client: AsyncClient, base_user_token):
    """Test getting notifications when user has notifications"""
    # First create a notification
    notification_data = {
        "title": "Test Notification",
        "message": "This is a test notification message"
    }
    
    create_response = await async_api_client.post(
        "/api/v1/notifications/",
        json=notification_data,
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    assert create_response.status_code == 200
    created_notification = create_response.json()
    
    # Now get all notifications
    response = await async_api_client.get(
        "/api/v1/notifications/",
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    assert response.status_code == 200
    
    data = response.json()
    assert "items" in data
    notifications_list = data["items"]
    assert len(notifications_list) == 1
    assert notifications_list[0]["id"] == created_notification["id"]
    assert notifications_list[0]["title"] == "Test Notification"


@pytest.mark.asyncio
async def test_get_notification_by_id(async_api_client: AsyncClient, base_user_token):
    """Test getting a specific notification by ID"""
    # First create a notification
    notification_data = {
        "title": "Test Notification",
        "message": "This is a test notification message"
    }
    
    create_response = await async_api_client.post(
        "/api/v1/notifications/",
        json=notification_data,
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    assert create_response.status_code == 200
    created_notification = create_response.json()
    
    # Now get the specific notification
    response = await async_api_client.get(
        f"/api/v1/notifications/{created_notification['id']}",
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    assert response.status_code == 200
    
    data = response.json()
    assert data["id"] == created_notification["id"]
    assert data["title"] == "Test Notification"
    assert data["message"] == "This is a test notification message"


@pytest.mark.asyncio
async def test_get_notification_not_found(async_api_client: AsyncClient, base_user_token):
    """Test getting a notification that doesn't exist"""
    response = await async_api_client.get(
        "/api/v1/notifications/99999",
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    assert response.status_code == 404
    assert "Notification not found" in response.json()["detail"]


@pytest.mark.asyncio
async def test_update_notification(async_api_client: AsyncClient, base_user_token):
    """Test updating a notification"""
    # First create a notification
    notification_data = {
        "title": "Original Title",
        "message": "Original message"
    }
    
    create_response = await async_api_client.post(
        "/api/v1/notifications/",
        json=notification_data,
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    assert create_response.status_code == 200
    created_notification = create_response.json()
    
    # Update the notification
    update_data = {
        "title": "Updated Title",
        "message": "Updated message",
        "is_read": True
    }
    
    response = await async_api_client.patch(
        f"/api/v1/notifications/{created_notification['id']}",
        json=update_data,
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    assert response.status_code == 200
    
    data = response.json()
    assert data["id"] == created_notification["id"]
    assert data["title"] == "Updated Title"
    assert data["message"] == "Updated message"
    assert data["is_read"] is True


@pytest.mark.asyncio
async def test_mark_notification_as_read(async_api_client: AsyncClient, base_user_token):
    """Test marking a notification as read"""
    # First create a notification
    notification_data = {
        "title": "Test Notification",
        "message": "This is a test notification message",
        "is_read": False
    }
    
    create_response = await async_api_client.post(
        "/api/v1/notifications/",
        json=notification_data,
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    assert create_response.status_code == 200
    created_notification = create_response.json()
    
    # Mark as read
    response = await async_api_client.post(
        f"/api/v1/notifications/{created_notification['id']}/mark-read",
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    assert response.status_code == 200
    
    data = response.json()
    assert data["id"] == created_notification["id"]
    assert data["is_read"] is True


@pytest.mark.asyncio
async def test_mark_all_notifications_as_read(async_api_client: AsyncClient, base_user_token):
    """Test marking all notifications as read"""
    # First create multiple notifications
    for i in range(3):
        notification_data = {
            "title": f"Test Notification {i+1}",
            "message": f"This is test notification message {i+1}",
            "is_read": False
        }
        
        response = await async_api_client.post(
            "/api/v1/notifications/",
            json=notification_data,
            headers={"Authorization": f"Bearer {base_user_token}"}
        )
        assert response.status_code == 200
    
    # Mark all as read
    response = await async_api_client.post(
        "/api/v1/notifications/mark-all-read",
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    assert response.status_code == 200
    
    data = response.json()
    assert data["count"] == 3
    assert "Marked 3 notifications as read" in data["message"]
    
    # Verify all notifications are marked as read
    get_response = await async_api_client.get(
        "/api/v1/notifications/",
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    assert get_response.status_code == 200
    
    notifications_data = get_response.json()
    assert "items" in notifications_data
    notifications_list = notifications_data["items"]
    assert len(notifications_list) == 3
    for notification in notifications_list:
        assert notification["is_read"] is True


@pytest.mark.asyncio
async def test_get_unread_count(async_api_client: AsyncClient, base_user_token):
    """Test getting unread notification count"""
    # Initially should be 0
    response = await async_api_client.get(
        "/api/v1/notifications/unread-count",
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    assert response.status_code == 200
    
    data = response.json()
    assert data["unread_count"] == 0
    
    # Create some unread notifications
    for i in range(2):
        notification_data = {
            "title": f"Test Notification {i+1}",
            "message": f"This is test notification message {i+1}",
            "is_read": False
        }
        
        response = await async_api_client.post(
            "/api/v1/notifications/",
            json=notification_data,
            headers={"Authorization": f"Bearer {base_user_token}"}
        )
        assert response.status_code == 200
    
    # Check unread count
    response = await async_api_client.get(
        "/api/v1/notifications/unread-count",
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    assert response.status_code == 200
    
    data = response.json()
    assert data["unread_count"] == 2


@pytest.mark.asyncio
async def test_delete_notification(async_api_client: AsyncClient, base_user_token):
    """Test deleting a notification (soft delete)"""
    # First create a notification
    notification_data = {
        "title": "Test Notification",
        "message": "This is a test notification message"
    }
    
    create_response = await async_api_client.post(
        "/api/v1/notifications/",
        json=notification_data,
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    assert create_response.status_code == 200
    created_notification = create_response.json()
    
    # Delete the notification
    response = await async_api_client.delete(
        f"/api/v1/notifications/{created_notification['id']}",
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    assert response.status_code == 200
    
    data = response.json()
    assert data["message"] == "Notification deleted successfully"
    
    # Verify notification is not accessible anymore
    get_response = await async_api_client.get(
        f"/api/v1/notifications/{created_notification['id']}",
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    assert get_response.status_code == 404


@pytest.mark.asyncio
async def test_filter_notifications_by_read_status(async_api_client: AsyncClient, base_user_token):
    """Test filtering notifications by read status"""
    # Create read and unread notifications
    read_notification = {
        "title": "Read Notification",
        "message": "This is a read notification",
        "is_read": True
    }
    
    unread_notification = {
        "title": "Unread Notification",
        "message": "This is an unread notification",
        "is_read": False
    }
    
    # Create notifications
    await async_api_client.post(
        "/api/v1/notifications/",
        json=read_notification,
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    
    await async_api_client.post(
        "/api/v1/notifications/",
        json=unread_notification,
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    
    # Get only unread notifications
    response = await async_api_client.get(
        "/api/v1/notifications/?is_read=false",
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    assert response.status_code == 200
    
    data = response.json()
    assert "items" in data
    notifications_list = data["items"]
    assert len(notifications_list) == 1
    assert notifications_list[0]["is_read"] is False
    assert notifications_list[0]["title"] == "Unread Notification"
    
    # Get only read notifications
    response = await async_api_client.get(
        "/api/v1/notifications/?is_read=true",
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    assert response.status_code == 200
    
    data = response.json()
    assert "items" in data
    notifications_list = data["items"]
    assert len(notifications_list) == 1
    assert notifications_list[0]["is_read"] is True
    assert notifications_list[0]["title"] == "Read Notification"


@pytest.mark.asyncio
async def test_notification_access_control(async_api_client: AsyncClient, base_user_token, another_user_token):
    """Test that users can only access their own notifications"""
    # Create notification for first user
    notification_data = {
        "title": "User 1 Notification",
        "message": "This is user 1's notification"
    }
    
    create_response = await async_api_client.post(
        "/api/v1/notifications/",
        json=notification_data,
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    assert create_response.status_code == 200
    created_notification = create_response.json()
    
    # Try to access with second user's token
    response = await async_api_client.get(
        f"/api/v1/notifications/{created_notification['id']}",
        headers={"Authorization": f"Bearer {another_user_token}"}
    )
    assert response.status_code == 404
    assert "Notification not found" in response.json()["detail"]
