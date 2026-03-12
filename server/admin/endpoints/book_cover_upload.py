from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import RedirectResponse

from server.core.postgres.setup_db import get_session
from server.book.services.book_cover_service import BookCoverService
from server.book.models.book import Book
from sqlalchemy import select
import os

router = APIRouter()

# Initialize templates
templates = Jinja2Templates(directory=os.path.join(os.path.dirname(__file__), "..", "templates"))


@router.get("/book-covers/{book_id}/upload", response_class=HTMLResponse)
async def upload_cover_page(book_id: int, request: Request):
    """Display upload form"""
    return templates.TemplateResponse("upload_cover.html", {
        "request": request,
        "book_id": book_id
    })


@router.post("/book-covers/{book_id}/upload")
async def upload_book_cover(
    book_id: int,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_session)
):
    """
    Upload cover image for a book
    """
    # Verify book exists
    result = await db.execute(select(Book).where(Book.id == book_id))
    book = result.scalar_one_or_none()
    
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    
    # Validate file type
    allowed_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.webp']
    file_extension = file.filename.lower().split('.')[-1] if '.' in file.filename else ''
    
    if f'.{file_extension}' not in allowed_extensions:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid file type. Allowed: {', '.join(allowed_extensions)}"
        )
    
    try:
        # Read file content
        file_content = await file.read()
        
        # Upload cover
        cover_service = BookCoverService()
        await cover_service.upload_book_cover(
            db=db,
            book_id=book_id,
            file_data=file_content,
            original_filename=file.filename
        )
        
        return {"message": f"Cover uploaded successfully for book {book_id}"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to upload cover: {str(e)}")


@router.delete("/book-covers/{book_id}/delete")
async def delete_book_cover(
    book_id: int,
    db: AsyncSession = Depends(get_session)
):
    """
    Delete cover image for a book
    """
    # Verify book exists
    result = await db.execute(select(Book).where(Book.id == book_id))
    book = result.scalar_one_or_none()
    
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    
    try:
        # Delete cover
        cover_service = BookCoverService()
        success = await cover_service.delete_book_cover(db, book_id)
        
        if success:
            return {"message": f"Cover deleted successfully for book {book_id}"}
        else:
            raise HTTPException(status_code=500, detail="Failed to delete cover")
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete cover: {str(e)}")



