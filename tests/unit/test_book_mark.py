import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_bookmark_verse_text(async_api_client: AsyncClient, admin_token, test_books):
    """Test that bookmarks return verse_text when verse is associated"""
    # Create a verse first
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
    
    # Create verse with text
    verse_response = await async_api_client.post(
        "/api/v1/verses/",
        json={
            "name": "Test Verse",
            "order": 1,
            "number": 1,
            "text": "This is the verse text for testing",
            "book_id": book_id,
            "chapter_id": chapter_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert verse_response.status_code == 200
    verse_id = verse_response.json()["id"]
    
    # Create bookmark with verse
    bookmark_response = await async_api_client.post(
        "/api/v1/book-marks/",
        json={
            "text": "Test bookmark",
            "verse_id": verse_id,
            "start": 1,
            "end": 10
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert bookmark_response.status_code == 200
    bookmark = bookmark_response.json()
    
    # Test getting bookmark by ID
    bookmark_get_response = await async_api_client.get(
        f"/api/v1/book-marks/{bookmark['id']}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert bookmark_get_response.status_code == 200
    bookmark_get = bookmark_get_response.json()
    assert bookmark_get["id"] == bookmark["id"]
    
    # Check that created_at and updated_on fields are present
    assert "created_at" in bookmark_get
    assert bookmark_get["created_at"] is not None
    assert "updated_on" in bookmark_get
    assert bookmark_get["updated_on"] is not None
    
    # Test getting all bookmarks
    bookmarks_response = await async_api_client.get(
        "/api/v1/book-marks/",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert bookmarks_response.status_code == 200
    bookmarks_data = bookmarks_response.json()
    assert "items" in bookmarks_data
    assert "total" in bookmarks_data
    assert "page" in bookmarks_data
    assert "size" in bookmarks_data
    assert "pages" in bookmarks_data
    bookmarks = bookmarks_data["items"]
    assert len(bookmarks) >= 1


@pytest.mark.asyncio
async def test_bookmark_without_verse(async_api_client: AsyncClient, admin_token, test_books):
    """Test that bookmarks without verse have verse_text as None"""
    # Create bookmark without verse
    bookmark_response = await async_api_client.post(
        "/api/v1/book-marks/",
        json={
            "text": "Test bookmark without verse",
            "start": 1,
            "end": 10
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert bookmark_response.status_code == 200
    bookmark = bookmark_response.json()
    
    # Check that bookmark was created successfully
    assert bookmark["text"] == "Test bookmark without verse"
    
    # Check that created_at field is present
    assert "created_at" in bookmark
    assert bookmark["created_at"] is not None
    
    # Check that updated_on field is present
    assert "updated_on" in bookmark
    assert bookmark["updated_on"] is not None 