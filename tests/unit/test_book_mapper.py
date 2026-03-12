import pytest
from httpx import AsyncClient





@pytest.mark.asyncio
async def test_base_user_token_works(async_api_client: AsyncClient, base_user_token):
    """Test that base_user_token fixture works correctly"""
    assert base_user_token is not None
    assert isinstance(base_user_token, str)
    assert len(base_user_token) > 0


@pytest.mark.asyncio
async def test_book_mapper_api_available(async_api_client: AsyncClient):
    """Test that BookMapper API is available"""
    response = await async_api_client.get("/api/v1/book-mappers/")
    assert response.status_code == 200
    book_mappers_data = response.json()
    assert "items" in book_mappers_data
    assert "total" in book_mappers_data
    assert "page" in book_mappers_data
    assert "size" in book_mappers_data
    assert "pages" in book_mappers_data
    assert isinstance(book_mappers_data["items"], list)


@pytest.mark.asyncio
async def test_create_translation_and_book(async_api_client: AsyncClient, base_language, admin_token):
    """Test creating translation and book to verify basic functionality"""
    
    # Create translation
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
    
    # Create book
    book_response = await async_api_client.post(
        "/api/v1/books/",
        json={
            "name": "Genesis",
            "code": "gen",
            "translation_id": translation_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert book_response.status_code == 200
    book = book_response.json()
    assert book['name'] == "Genesis"
    assert book['code'] == "gen"


@pytest.mark.asyncio
async def test_book_mapper_create_with_same_codes_success(async_api_client: AsyncClient, base_language, admin_token):
    """Test creating BookMapper with books having same codes - should succeed"""
    
    # Create translation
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
    
    # Create first book with code "gen"
    book1_response = await async_api_client.post(
        "/api/v1/books/",
        json={
            "name": "Genesis",
            "code": "gen",
            "translation_id": translation_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert book1_response.status_code == 200
    book1 = book1_response.json()
    
    # Create second book with same code "gen"
    book2_response = await async_api_client.post(
        "/api/v1/books/",
        json={
            "name": "Genesis Second",
            "code": "gen",
            "translation_id": translation_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert book2_response.status_code == 200
    book2 = book2_response.json()
    
    # Create BookMapper between books with same codes - should succeed
    book_mapper_response = await async_api_client.post(
        "/api/v1/book-mappers/",
        json={
            "from_book_id": book1['id'],
            "to_book_id": book2['id']
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert book_mapper_response.status_code == 200
    book_mapper = book_mapper_response.json()
    assert book_mapper['from_book_id'] == book1['id']
    assert book_mapper['to_book_id'] == book2['id']


@pytest.mark.asyncio
async def test_book_mapper_create_with_different_codes_fails(async_api_client: AsyncClient, base_language, admin_token):
    """Test creating BookMapper with books having different codes - should fail"""
    
    # Create translation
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
    
    # Create first book with code "gen"
    book1_response = await async_api_client.post(
        "/api/v1/books/",
        json={
            "name": "Genesis",
            "code": "gen",
            "translation_id": translation_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert book1_response.status_code == 200
    book1 = book1_response.json()
    
    # Create second book with different code "exo"
    book2_response = await async_api_client.post(
        "/api/v1/books/",
        json={
            "name": "Exodus",
            "code": "exo",
            "translation_id": translation_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert book2_response.status_code == 200
    book2 = book2_response.json()
    
    # Create BookMapper between books with different codes - should fail
    book_mapper_response = await async_api_client.post(
        "/api/v1/book-mappers/",
        json={
            "from_book_id": book1['id'],
            "to_book_id": book2['id']
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert book_mapper_response.status_code == 400
    error_detail = book_mapper_response.json()['detail']
    assert "different codes" in error_detail
    assert "gen" in error_detail
    assert "exo" in error_detail


@pytest.mark.asyncio
async def test_book_mapper_create_with_empty_codes_fails(async_api_client: AsyncClient, base_language, admin_token):
    """Test creating BookMapper with books having empty codes - should fail"""
    
    # Create translation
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
    
    # Create first book with empty code
    book1_response = await async_api_client.post(
        "/api/v1/books/",
        json={
            "name": "Book Without Code",
            "code": None,
            "translation_id": translation_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert book1_response.status_code == 200
    book1 = book1_response.json()
    
    # Create second book with empty code
    book2_response = await async_api_client.post(
        "/api/v1/books/",
        json={
            "name": "Another Book Without Code",
            "code": None,
            "translation_id": translation_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert book2_response.status_code == 200
    book2 = book2_response.json()
    
    # Create BookMapper between books with empty codes - should fail
    book_mapper_response = await async_api_client.post(
        "/api/v1/book-mappers/",
        json={
            "from_book_id": book1['id'],
            "to_book_id": book2['id']
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert book_mapper_response.status_code == 400
    error_detail = book_mapper_response.json()['detail']
    assert "empty code" in error_detail


@pytest.mark.asyncio
async def test_book_mapper_create_with_one_empty_code_fails(async_api_client: AsyncClient, base_language, admin_token):
    """Test creating BookMapper with one book having empty code - should fail"""
    
    # Create translation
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
    
    # Create first book with code "gen"
    book1_response = await async_api_client.post(
        "/api/v1/books/",
        json={
            "name": "Genesis",
            "code": "gen",
            "translation_id": translation_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert book1_response.status_code == 200
    book1 = book1_response.json()
    
    # Create second book with empty code
    book2_response = await async_api_client.post(
        "/api/v1/books/",
        json={
            "name": "Book Without Code",
            "code": None,
            "translation_id": translation_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert book2_response.status_code == 200
    book2 = book2_response.json()
    
    # Create BookMapper between book with code and book without code - should fail
    book_mapper_response = await async_api_client.post(
        "/api/v1/book-mappers/",
        json={
            "from_book_id": book1['id'],
            "to_book_id": book2['id']
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert book_mapper_response.status_code == 400
    error_detail = book_mapper_response.json()['detail']
    assert "empty code" in error_detail


@pytest.mark.asyncio
async def test_book_mapper_create_duplicate_fails(async_api_client: AsyncClient, base_language, admin_token):
    """Test creating duplicate BookMapper - should fail"""
    
    # Create translation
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
    
    # Create two books with same code
    book1_response = await async_api_client.post(
        "/api/v1/books/",
        json={
            "name": "Genesis 1",
            "code": "gen",
            "translation_id": translation_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert book1_response.status_code == 200
    book1 = book1_response.json()
    
    book2_response = await async_api_client.post(
        "/api/v1/books/",
        json={
            "name": "Genesis 2",
            "code": "gen",
            "translation_id": translation_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert book2_response.status_code == 200
    book2 = book2_response.json()
    
    # Create first BookMapper - should succeed
    book_mapper1_response = await async_api_client.post(
        "/api/v1/book-mappers/",
        json={
            "from_book_id": book1['id'],
            "to_book_id": book2['id']
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert book_mapper1_response.status_code == 200
    
    # Create duplicate BookMapper - should fail
    book_mapper2_response = await async_api_client.post(
        "/api/v1/book-mappers/",
        json={
            "from_book_id": book1['id'],
            "to_book_id": book2['id']
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert book_mapper2_response.status_code == 400
    error_detail = book_mapper2_response.json()['detail']
    assert "already exists" in error_detail


@pytest.mark.asyncio
async def test_book_mapper_read_list(async_api_client: AsyncClient, base_language, admin_token):
    """Test reading list of BookMappers"""
    
    # Create translation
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
    
    # Create two books with same code
    book1_response = await async_api_client.post(
        "/api/v1/books/",
        json={
            "name": "Genesis 1",
            "code": "gen",
            "translation_id": translation_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert book1_response.status_code == 200
    book1 = book1_response.json()
    
    book2_response = await async_api_client.post(
        "/api/v1/books/",
        json={
            "name": "Genesis 2",
            "code": "gen",
            "translation_id": translation_id
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert book2_response.status_code == 200
    book2 = book2_response.json()
    
    # Create BookMapper
    book_mapper_response = await async_api_client.post(
        "/api/v1/book-mappers/",
        json={
            "from_book_id": book1['id'],
            "to_book_id": book2['id']
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert book_mapper_response.status_code == 200
    
    # Read list of BookMappers
    book_mappers_response = await async_api_client.get("/api/v1/book-mappers/")
    assert book_mappers_response.status_code == 200
    book_mappers_data = book_mappers_response.json()
    assert "items" in book_mappers_data
    assert "total" in book_mappers_data
    assert "page" in book_mappers_data
    assert "size" in book_mappers_data
    assert "pages" in book_mappers_data
    book_mappers = book_mappers_data["items"]
    assert len(book_mappers) > 0
    assert any(bm['from_book_id'] == book1['id'] and bm['to_book_id'] == book2['id'] for bm in book_mappers) 