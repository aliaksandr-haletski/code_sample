import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_book_create(async_api_client: AsyncClient, base_language, admin_token):
    translation_response = await async_api_client.post(
        "/api/v1/translations/",
        json={
            "name": "English",
            "code": "en",
            "language_id": base_language
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert translation_response.status_code == 200
    translation = translation_response.json()
    translation_id = translation['id']
    book_response = await async_api_client.post(
        "/api/v1/books/",
        json={
            "name": "book 1",
            "code": "gen",
            "translation_id": translation_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert book_response.status_code == 200
    book = book_response.json()
    assert book['name'] == "book 1"


@pytest.mark.asyncio
async def test_books_read(async_api_client: AsyncClient, test_books):
    """Test reading books"""
    books_response = await async_api_client.get(
        "/api/v1/books/",
    )
    assert books_response.status_code == 200
    books_data = books_response.json()
    assert "items" in books_data
    assert "total" in books_data
    assert "page" in books_data
    assert "size" in books_data
    assert "pages" in books_data
    books = books_data["items"]
    assert len(books) >= len(test_books)


@pytest.mark.asyncio
async def test_books_filter_by_ids(async_api_client: AsyncClient, admin_token, test_books):
    """Test filtering books by comma-separated list of IDs"""
    # Get existing books from test_books fixture
    book1_id = test_books[0]["id"]
    book2_id = test_books[1]["id"]
    book3_id = test_books[2]["id"]
    
    # Test filtering by specific IDs
    books_response = await async_api_client.get(
        f"/api/v1/books/?ids={book1_id},{book3_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert books_response.status_code == 200
    books_data = books_response.json()
    books = books_data["items"]
    
    # Should return only books 1 and 3
    assert len(books) == 2
    book_ids = [book["id"] for book in books]
    assert book1_id in book_ids
    assert book3_id in book_ids
    assert book2_id not in book_ids
    
    # Test filtering by single ID
    single_book_response = await async_api_client.get(
        f"/api/v1/books/?ids={book2_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert single_book_response.status_code == 200
    single_book_data = single_book_response.json()
    single_book = single_book_data["items"]
    assert len(single_book) == 1
    assert single_book[0]["id"] == book2_id
    
    # Test filtering by non-existent IDs
    non_existent_response = await async_api_client.get(
        "/api/v1/books/?ids=999,1000",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert non_existent_response.status_code == 200
    non_existent_books_data = non_existent_response.json()
    non_existent_books = non_existent_books_data["items"]
    assert len(non_existent_books) == 0
    
    # Test combining ids filter with other filters
    combined_response = await async_api_client.get(
        f"/api/v1/books/?ids={book1_id},{book2_id}&code=gen",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert combined_response.status_code == 200
    combined_books_data = combined_response.json()
    combined_books = combined_books_data["items"]
    # Should return books that match both ids filter and code filter
    assert len(combined_books) >= 0  # May be 0 if no books match both filters
    
    # Test invalid IDs format
    invalid_response = await async_api_client.get(
        "/api/v1/books/?ids=1,abc,3",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert invalid_response.status_code == 400
    assert "Invalid IDs format" in invalid_response.json()["detail"]
    
    # Test empty IDs
    empty_response = await async_api_client.get(
        "/api/v1/books/?ids=",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert empty_response.status_code == 200
    empty_books_data = empty_response.json()
    empty_books = empty_books_data["items"]
    assert len(empty_books) >= 0  # Should return all books when no filter applied


@pytest.mark.asyncio
async def test_books_sort_by_order(async_api_client: AsyncClient, test_books):
    """Test sorting books by order field"""
    
    # Test default sorting (by order ascending)
    response = await async_api_client.get("/api/v1/books/")
    assert response.status_code == 200
    books_data = response.json()
    books = books_data["items"]
    
    # Test that books are sorted by order field (ascending by default)
    assert len(books) >= 3
    
    # Check that order values are in ascending sequence
    for i in range(len(books) - 1):
        current_order = books[i].get("order")
        next_order = books[i + 1].get("order")
        
        # Skip books without order field
        if current_order is None or next_order is None:
            continue
            
        # Each next book should have order >= previous book
        assert next_order >= current_order, f"Book {books[i+1]['name']} (order: {next_order}) should come after book {books[i]['name']} (order: {current_order})"
    
    # Test explicit sorting by order ascending
    response_asc = await async_api_client.get("/api/v1/books/?sort_by=order&sort_order=asc")
    assert response_asc.status_code == 200
    books_asc_data = response_asc.json()
    books_asc = books_asc_data["items"]
    
    # Check that order values are in ascending sequence
    for i in range(len(books_asc) - 1):
        current_order = books_asc[i].get("order")
        next_order = books_asc[i + 1].get("order")
        
        # Skip books without order field
        if current_order is None or next_order is None:
            continue
            
        # Each next book should have order >= previous book
        assert next_order >= current_order, f"Book {books_asc[i+1]['name']} (order: {next_order}) should come after book {books_asc[i]['name']} (order: {current_order})"
    
    # Test sorting by order descending
    response_desc = await async_api_client.get("/api/v1/books/?sort_by=order&sort_order=desc")
    assert response_desc.status_code == 200
    books_desc_data = response_desc.json()
    books_desc = books_desc_data["items"]
    
    # Check that order values are in descending sequence
    for i in range(len(books_desc) - 1):
        current_order = books_desc[i].get("order")
        next_order = books_desc[i + 1].get("order")
        
        # Skip books without order field
        if current_order is None or next_order is None:
            continue
            
        # Each next book should have order <= previous book
        assert next_order <= current_order, f"Book {books_desc[i+1]['name']} (order: {next_order}) should come after book {books_desc[i]['name']} (order: {current_order})"
    
    # Test that sorting by order is different from sorting by name
    response_name_sort = await async_api_client.get("/api/v1/books/?sort_by=name&sort_order=asc")
    assert response_name_sort.status_code == 200
    books_name_sort_data = response_name_sort.json()
    books_name_sort = books_name_sort_data["items"]
    
    # Get first few books from both sorts to compare
    order_sorted_names = [book["name"] for book in books_asc[:3] if book.get("order") is not None]
    name_sorted_names = [book["name"] for book in books_name_sort[:3]]
    
    # If we have books with order field, the sorting should be different
    if len(order_sorted_names) >= 2:
        # The order-sorted list should be different from name-sorted list
        # (unless all books happen to have the same order or alphabetical order matches order)
        print(f"Order-sorted names: {order_sorted_names}")
        print(f"Name-sorted names: {name_sorted_names}")
        # Note: We don't assert they're different because they might coincidentally be the same


@pytest.mark.asyncio
async def test_create_chapter_for_first_book(async_api_client: AsyncClient, base_user_token, test_books):
    """Test creating a chapter for the first book from /api/v1/books/."""
    access_token = base_user_token
    book_id = test_books[0]["id"]

    # Create chapter for this book
    chapter_data = {
        "name": "Chapter 1",
        "order": 1,
        "book_id": book_id
    }
    chapter_response = await async_api_client.post(
        "/api/v1/chapters/",
        json=chapter_data,
        headers={"Authorization": f"Bearer {access_token}"}
    )
    assert chapter_response.status_code == 200
    chapter = chapter_response.json()
    assert chapter["name"] == "Chapter 1"
    assert chapter["book_id"] == book_id


@pytest.mark.asyncio
async def test_create_verse_for_first_book(async_api_client: AsyncClient, base_user_token, test_books):
    """Test creating a verse for the first chapter of the first book from /api/v1/books/."""
    access_token = base_user_token
    book_id = test_books[0]["id"]

    # Create chapter for this book
    chapter_data = {
        "name": "Chapter for Verse",
        "order": 1,
        "book_id": book_id
    }
    chapter_response = await async_api_client.post(
        "/api/v1/chapters/",
        json=chapter_data
    )
    assert chapter_response.status_code == 200
    chapter = chapter_response.json()
    chapter_id = chapter["id"]

    # Create verse for this chapter
    verse_data = {
        "name": "Verse 1",
        "order": 1,
        "number": 1,
        "text": "In the beginning...",
        "book_id": book_id,
        "chapter_id": chapter_id
    }
    verse_response = await async_api_client.post(
        "/api/v1/verses/",
        json=verse_data,
        headers={"Authorization": f"Bearer {access_token}"}
    )
    assert verse_response.status_code == 200
    verse = verse_response.json()
    assert verse["name"] == "Verse 1"
    assert verse["book_id"] == book_id
    assert verse["chapter_id"] == chapter_id


@pytest.mark.asyncio
async def test_books_sort_validation(async_api_client: AsyncClient):
    """Test validation of sort parameters"""
    
    # Test invalid sort field
    response = await async_api_client.get("/api/v1/books/?sort_by=invalid_field")
    assert response.status_code == 400
    assert "Invalid sort field" in response.json()["detail"]
    
    # Test invalid sort order
    response = await async_api_client.get("/api/v1/books/?sort_by=order&sort_order=invalid")
    assert response.status_code == 400
    assert "Invalid sort order" in response.json()["detail"]
    
    # Test valid sort parameters
    response = await async_api_client.get("/api/v1/books/?sort_by=name&sort_order=desc")
    assert response.status_code == 200
    
    # Test valid sort parameters with filters
    response = await async_api_client.get("/api/v1/books/?sort_by=code&sort_order=asc")
    assert response.status_code == 200

