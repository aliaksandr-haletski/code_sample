from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Sequence
from fastapi_pagination import Page, add_pagination, paginate
from fastapi_pagination.utils import disable_installed_extensions_check

disable_installed_extensions_check()
from server.book.schemas.book_schema import BookCreate, BookUpdate, BookRead, UniqueBookItem, BookStatsResponse
from server.book.services.book_service import BookService
from server.core.postgres.setup_db import get_session

router = APIRouter()


@router.get("/", response_model=Page[BookRead])
async def read_books(
    code: str = None, 
    translation_id: int = None, 
    original_book_id: int = None,
    ids: str = Query(None, description="Filter books by comma-separated list of IDs (e.g., '1,2,3,4')"),
    sort_by: str = Query("order", description="Sort field: 'order', 'name', 'code', 'created_at'"),
    sort_order: str = Query("asc", description="Sort order: 'asc' or 'desc'"),
    db: AsyncSession = Depends(get_session)
):
    # Parse ids string to list of integers
    ids_list = None
    if ids:
        try:
            ids_list = [int(id_str.strip()) for id_str in ids.split(',') if id_str.strip()]
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid IDs format. Use comma-separated integers (e.g., '1,2,3,4')")
    
    # Validate sort parameters
    allowed_sort_fields = ["order", "name", "code", "created_at"]
    if sort_by not in allowed_sort_fields:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid sort field. Allowed: {', '.join(allowed_sort_fields)}"
        )
    
    if sort_order not in ["asc", "desc"]:
        raise HTTPException(
            status_code=400, 
            detail="Invalid sort order. Use 'asc' or 'desc'"
        )

    # Filter and sort books
    books = await BookService.get_multi(
        db, 
        code=code, 
        translation_id=translation_id, 
        original_book_id=original_book_id, 
        ids=ids_list,
        sort_by=sort_by,
        sort_order=sort_order
    )

    return paginate(books)

@router.get("/unique-canonical", response_model=list[UniqueBookItem])
async def get_unique_books_canonical_order(
    db: AsyncSession = Depends(get_session)
):
    """
    Get unique books in canonical order.
    
    Returns a list of unique book codes with their names, sorted by code.
    This endpoint is useful for creating dropdowns with all unique books
    in their canonical order.
    
    Returns:
        list[UniqueBookItem]: List of unique books with code and name
    """
    return await BookService.get_unique_books_canonical_order(db)

@router.get("/{book_id}", response_model=BookRead)
async def read_book(book_id: int, db: AsyncSession = Depends(get_session)):
    book = await BookService.get(db, book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return book

@router.get("/{book_id}/stats", response_model=BookStatsResponse)
async def get_book_stats(book_id: int, db: AsyncSession = Depends(get_session)):
    """
    Get book statistics including chapter and verse counts.
    
    Returns book details with:
    - All standard book fields (name, name_native, code, etc.)
    - chapters: Number of chapters in the book
    - verses: Total number of verses in all chapters
    """
    stats = await BookService.get_book_stats(db, book_id)
    if not stats:
        raise HTTPException(status_code=404, detail="Book not found")
    
    # Convert book to BookRead first, then add statistics
    book_read = BookRead.model_validate(stats["book"])
    
    # Create BookStatsResponse with statistics
    return BookStatsResponse(
        **book_read.model_dump(),
        chapters=stats["chapters"],
        verses=stats["verses"],
        chapters_details=stats["chapters_details"]
    )

@router.post("/", response_model=BookRead)
async def create_book(book_in: BookCreate, db: AsyncSession = Depends(get_session)):
    return await BookService.create(db, book_in)

@router.put("/{book_id}", response_model=BookRead)
async def update_book(book_id: int, book_in: BookUpdate, db: AsyncSession = Depends(get_session)):
    book = await BookService.get(db, book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return await BookService.update(db, book, book_in)

@router.delete("/{book_id}", response_model=BookRead)
async def delete_book(book_id: int, db: AsyncSession = Depends(get_session)):
    book = await BookService.remove(db, book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return book

add_pagination(router)
