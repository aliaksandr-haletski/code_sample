import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_default_reader_settings(async_api_client: AsyncClient, base_user_token):
    """Test getting default reader settings for authenticated user"""
    response = await async_api_client.get(
        "/api/v1/reader-settings/",
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    assert response.status_code == 200
    
    data = response.json()
    assert "id" in data
    assert "user_id" in data
    assert "font_size" in data
    assert "font_weight" in data
    assert "created_at" in data
    assert "updated_on" in data
    
    # Check default values
    assert data["font_size"] == 16
    assert data["font_weight"] == "normal"


@pytest.mark.asyncio
async def test_update_reader_settings(async_api_client: AsyncClient, base_user_token):
    """Test updating reader settings"""
    # First get current settings
    get_response = await async_api_client.get(
        "/api/v1/reader-settings/",
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    assert get_response.status_code == 200
    
    # Update font size
    update_data = {"font_size": 20}
    update_response = await async_api_client.patch(
        "/api/v1/reader-settings/",
        json=update_data,
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    assert update_response.status_code == 200
    
    data = update_response.json()
    assert data["font_size"] == 20
    assert data["font_weight"] == "normal"  # Should remain unchanged
    
    # Update font weight
    update_data = {"font_weight": "bold"}
    update_response = await async_api_client.patch(
        "/api/v1/reader-settings/",
        json=update_data,
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    assert update_response.status_code == 200
    
    data = update_response.json()
    assert data["font_size"] == 20  # Should remain unchanged
    assert data["font_weight"] == "bold"


@pytest.mark.asyncio
async def test_create_custom_reader_settings(async_api_client: AsyncClient, base_user_token):
    """Test creating custom reader settings"""
    # Delete existing settings first (may not exist, so 404 is OK)
    delete_response = await async_api_client.delete(
        "/api/v1/reader-settings/",
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    # 404 is expected if settings don't exist yet
    assert delete_response.status_code in [200, 404]
    
    # Create new custom settings
    create_data = {"font_size": 24, "font_weight": "600"}
    create_response = await async_api_client.post(
        "/api/v1/reader-settings/",
        json=create_data,
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    assert create_response.status_code == 200
    
    data = create_response.json()
    assert data["font_size"] == 24
    assert data["font_weight"] == "600"


@pytest.mark.asyncio
async def test_validation_font_size(async_api_client: AsyncClient, base_user_token):
    """Test font size validation"""
    # Test too small font size
    update_data = {"font_size": 5}
    response = await async_api_client.patch(
        "/api/v1/reader-settings/",
        json=update_data,
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    assert response.status_code == 422  # Validation error
    
    # Test too large font size
    update_data = {"font_size": 100}
    response = await async_api_client.patch(
        "/api/v1/reader-settings/",
        json=update_data,
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    assert response.status_code == 422  # Validation error


@pytest.mark.asyncio
async def test_validation_font_weight(async_api_client: AsyncClient, base_user_token):
    """Test font weight validation"""
    # Test invalid font weight
    update_data = {"font_weight": "invalid_weight"}
    response = await async_api_client.patch(
        "/api/v1/reader-settings/",
        json=update_data,
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    assert response.status_code == 422  # Validation error
    
    # Test valid font weight
    update_data = {"font_weight": "700"}
    response = await async_api_client.patch(
        "/api/v1/reader-settings/",
        json=update_data,
        headers={"Authorization": f"Bearer {base_user_token}"}
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_unauthorized_access(async_api_client: AsyncClient):
    """Test that unauthorized users cannot access reader settings"""
    response = await async_api_client.get("/api/v1/reader-settings/")
    assert response.status_code == 403  # Forbidden (JWT auth returns 403)
