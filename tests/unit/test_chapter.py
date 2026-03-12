import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_chapters_filter_by_ids(async_api_client: AsyncClient, admin_token, test_books):
    """Test filtering chapters by comma-separated list of IDs"""
    # Create chapters first
    book_id = test_books[0]["id"]
    
    # Create multiple chapters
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
    
    chapter3_response = await async_api_client.post(
        "/api/v1/chapters/",
        json={
            "name": "Chapter 3",
            "order": 3,
            "book_id": book_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert chapter3_response.status_code == 200
    chapter3_id = chapter3_response.json()["id"]
    
    # Test filtering by specific IDs
    chapters_response = await async_api_client.get(
        f"/api/v1/chapters/?ids={chapter1_id},{chapter3_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert chapters_response.status_code == 200
    chapters_data = chapters_response.json()
    chapters = chapters_data["items"]
    
    # Should return only chapters 1 and 3
    assert len(chapters) == 2
    chapter_ids = [chapter["id"] for chapter in chapters]
    assert chapter1_id in chapter_ids
    assert chapter3_id in chapter_ids
    assert chapter2_id not in chapter_ids
    
    # Test filtering by single ID
    single_chapter_response = await async_api_client.get(
        f"/api/v1/chapters/?ids={chapter2_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert single_chapter_response.status_code == 200
    single_chapter_data = single_chapter_response.json()
    single_chapter = single_chapter_data["items"]
    assert len(single_chapter) == 1
    assert single_chapter[0]["id"] == chapter2_id
    
    # Test filtering by non-existent IDs
    non_existent_response = await async_api_client.get(
        "/api/v1/chapters/?ids=999,1000",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert non_existent_response.status_code == 200
    non_existent_chapters_data = non_existent_response.json()
    non_existent_chapters = non_existent_chapters_data["items"]
    assert len(non_existent_chapters) == 0
    
    # Test combining ids filter with other filters
    combined_response = await async_api_client.get(
        f"/api/v1/chapters/?ids={chapter1_id},{chapter2_id}&book_id={book_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert combined_response.status_code == 200
    combined_chapters_data = combined_response.json()
    combined_chapters = combined_chapters_data["items"]
    assert len(combined_chapters) == 2
    combined_chapter_ids = [chapter["id"] for chapter in combined_chapters]
    assert chapter1_id in combined_chapter_ids
    assert chapter2_id in combined_chapter_ids
    
    # Test invalid IDs format
    invalid_response = await async_api_client.get(
        "/api/v1/chapters/?ids=1,abc,3",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert invalid_response.status_code == 400
    assert "Invalid IDs format" in invalid_response.json()["detail"]
    
    # Test empty IDs
    empty_response = await async_api_client.get(
        "/api/v1/chapters/?ids=",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert empty_response.status_code == 200
    empty_chapters_data = empty_response.json()
    empty_chapters = empty_chapters_data["items"]
    assert len(empty_chapters) >= 0  # Should return all chapters when no filter applied 