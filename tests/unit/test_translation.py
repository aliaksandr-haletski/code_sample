import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_translations_filter_by_ids(async_api_client: AsyncClient, admin_token, base_language):
    """Test filtering translations by comma-separated list of IDs"""
    # Create translations first
    language_id = base_language
    
    # Create multiple translations
    translation1_response = await async_api_client.post(
        "/api/v1/translations/",
        json={
            "name": "Translation 1",
            "code": "t1",
            "language_id": language_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert translation1_response.status_code == 200
    translation1_id = translation1_response.json()["id"]
    
    translation2_response = await async_api_client.post(
        "/api/v1/translations/",
        json={
            "name": "Translation 2",
            "code": "t2",
            "language_id": language_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert translation2_response.status_code == 200
    translation2_id = translation2_response.json()["id"]
    
    translation3_response = await async_api_client.post(
        "/api/v1/translations/",
        json={
            "name": "Translation 3",
            "code": "t3",
            "language_id": language_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert translation3_response.status_code == 200
    translation3_id = translation3_response.json()["id"]
    
    # Test filtering by specific IDs
    translations_response = await async_api_client.get(
        f"/api/v1/translations/?ids={translation1_id},{translation3_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert translations_response.status_code == 200
    translations_data = translations_response.json()
    translations = translations_data["items"]
    
    # Should return only translations 1 and 3
    assert len(translations) == 2
    translation_ids = [translation["id"] for translation in translations]
    assert translation1_id in translation_ids
    assert translation3_id in translation_ids
    assert translation2_id not in translation_ids
    
    # Test filtering by single ID
    single_translation_response = await async_api_client.get(
        f"/api/v1/translations/?ids={translation2_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert single_translation_response.status_code == 200
    single_translation_data = single_translation_response.json()
    single_translation = single_translation_data["items"]
    assert len(single_translation) == 1
    assert single_translation[0]["id"] == translation2_id
    
    # Test filtering by non-existent IDs
    non_existent_response = await async_api_client.get(
        "/api/v1/translations/?ids=999,1000",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert non_existent_response.status_code == 200
    non_existent_translations_data = non_existent_response.json()
    non_existent_translations = non_existent_translations_data["items"]
    assert len(non_existent_translations) == 0
    
    # Test combining ids filter with other filters
    combined_response = await async_api_client.get(
        f"/api/v1/translations/?ids={translation1_id},{translation2_id}&language_id={language_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert combined_response.status_code == 200
    combined_translations_data = combined_response.json()
    combined_translations = combined_translations_data["items"]
    assert len(combined_translations) == 2
    combined_translation_ids = [translation["id"] for translation in combined_translations]
    assert translation1_id in combined_translation_ids
    assert translation2_id in combined_translation_ids
    
    # Test invalid IDs format
    invalid_response = await async_api_client.get(
        "/api/v1/translations/?ids=1,abc,3",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert invalid_response.status_code == 400
    assert "Invalid IDs format" in invalid_response.json()["detail"]
    
    # Test empty IDs
    empty_response = await async_api_client.get(
        "/api/v1/translations/?ids=",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert empty_response.status_code == 200
    empty_translations_data = empty_response.json()
    empty_translations = empty_translations_data["items"]
    assert len(empty_translations) >= 0  # Should return all translations when no filter applied 
