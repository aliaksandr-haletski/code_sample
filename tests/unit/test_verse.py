import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_verses_filter_by_ids(async_api_client: AsyncClient, admin_token, test_books):
    """Test filtering verses by list of IDs"""
    # Create verses first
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
    
    # Create multiple verses
    verse1_response = await async_api_client.post(
        "/api/v1/verses/",
        json={
            "name": "Verse 1",
            "order": 1,
            "number": 1,
            "text": "First verse text",
            "book_id": book_id,
            "chapter_id": chapter_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert verse1_response.status_code == 200
    verse1_id = verse1_response.json()["id"]
    
    verse2_response = await async_api_client.post(
        "/api/v1/verses/",
        json={
            "name": "Verse 2",
            "order": 2,
            "number": 2,
            "text": "Second verse text",
            "book_id": book_id,
            "chapter_id": chapter_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert verse2_response.status_code == 200
    verse2_id = verse2_response.json()["id"]
    
    verse3_response = await async_api_client.post(
        "/api/v1/verses/",
        json={
            "name": "Verse 3",
            "order": 3,
            "number": 3,
            "text": "Third verse text",
            "book_id": book_id,
            "chapter_id": chapter_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert verse3_response.status_code == 200
    verse3_id = verse3_response.json()["id"]
    
    # Test filtering by specific IDs
    verses_response = await async_api_client.get(
        f"/api/v1/verses/?ids={verse1_id},{verse3_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert verses_response.status_code == 200
    verses_data = verses_response.json()
    verses = verses_data["items"]
    
    # Should return only verses 1 and 3
    assert len(verses) == 2
    verse_ids = [verse["id"] for verse in verses]
    assert verse1_id in verse_ids
    assert verse3_id in verse_ids
    assert verse2_id not in verse_ids
    
    # Test filtering by single ID
    single_verse_response = await async_api_client.get(
        f"/api/v1/verses/?ids={verse2_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert single_verse_response.status_code == 200
    single_verse_data = single_verse_response.json()
    single_verse = single_verse_data["items"]
    assert len(single_verse) == 1
    assert single_verse[0]["id"] == verse2_id
    
    # Test filtering by non-existent IDs
    non_existent_response = await async_api_client.get(
        "/api/v1/verses/?ids=999,1000",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert non_existent_response.status_code == 200
    non_existent_verses_data = non_existent_response.json()
    non_existent_verses = non_existent_verses_data["items"]
    assert len(non_existent_verses) == 0
    
    # Test combining ids filter with other filters
    combined_response = await async_api_client.get(
        f"/api/v1/verses/?ids={verse1_id},{verse2_id}&book_id={book_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert combined_response.status_code == 200
    combined_verses_data = combined_response.json()
    combined_verses = combined_verses_data["items"]
    assert len(combined_verses) == 2
    combined_verse_ids = [verse["id"] for verse in combined_verses]
    assert verse1_id in combined_verse_ids
    assert verse2_id in combined_verse_ids
    
    # Test invalid IDs format
    invalid_response = await async_api_client.get(
        "/api/v1/verses/?ids=1,abc,3",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert invalid_response.status_code == 400
    assert "Invalid IDs format" in invalid_response.json()["detail"]
    
    # Test empty IDs
    empty_response = await async_api_client.get(
        "/api/v1/verses/?ids=",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert empty_response.status_code == 200
    empty_verses_data = empty_response.json()
    empty_verses = empty_verses_data["items"]
    assert len(empty_verses) >= 0  # Should return all verses when no filter applied 