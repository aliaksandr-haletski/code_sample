import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession

from server.book.services.book_cover_service import BookCoverService
from server.book.schemas.book_cover_schema import BookCoverUploadResponse, BookCoverUrlResponse
from server.core.postgres.setup_db import get_session
from server.user.services.jwt_auth_service import jwt_auth
from server.user.decorators.admin_required_decorator import get_admin_user

logger = logging.getLogger()

router = APIRouter()


@router.post("/{book_id}/upload", response_model=BookCoverUploadResponse)
async def upload_book_cover(
    book_id: int,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_session),
    admin_user=Depends(get_admin_user)
):
    """
    Upload book cover image
    
    Only administrators can upload book covers.
    Supported formats: JPG, JPEG, PNG, GIF, WEBP
    """
    # Validate file type
    allowed_types = ["image/jpeg", "image/jpg", "image/png", "image/gif", "image/webp"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: {', '.join(allowed_types)}"
        )
    
    # Validate file size (max 10MB)
    max_size = 10 * 1024 * 1024  # 10MB
    if file.size and file.size > max_size:
        raise HTTPException(
            status_code=400,
            detail="File size too large. Maximum size is 10MB"
        )
    
    try:
        # Read file content
        file_content = await file.read()
        
        # Upload cover
        book_cover_service = BookCoverService()
        s3_key, filename, file_size = await book_cover_service.upload_book_cover(
            db=db,
            book_id=book_id,
            file_data=file_content,
            original_filename=file.filename
        )
        
        return BookCoverUploadResponse(
            s3_key=s3_key,
            filename=filename,
            file_size=file_size,
            book_id=book_id
        )
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to upload book cover: {e}")
        raise HTTPException(status_code=500, detail="Failed to upload book cover")


@router.get("/{book_id}/url", response_model=BookCoverUrlResponse)
async def get_book_cover_url(
    book_id: int,
    expires_in: int = 3600,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """
    Get pre-signed URL for book cover image
    
    Available to all authenticated users.
    
    Args:
        book_id: ID of the book
        expires_in: URL expiration time in seconds (default: 1 hour)
    """
    try:
        book_cover_service = BookCoverService()
        cover_url = await book_cover_service.get_book_cover_url(
            db=db,
            book_id=book_id,
            expires_in=expires_in
        )
        
        return BookCoverUrlResponse(
            book_id=book_id,
            cover_url=cover_url
        )
        
    except Exception as e:
        logger.error(f"Failed to get book cover URL: {e}")
        raise HTTPException(status_code=500, detail="Failed to get book cover URL")


@router.delete("/{book_id}")
async def delete_book_cover(
    book_id: int,
    db: AsyncSession = Depends(get_session),
    admin_user=Depends(get_admin_user)
):
    """
    Delete book cover image
    
    Only administrators can delete book covers.
    """
    try:
        book_cover_service = BookCoverService()
        success = await book_cover_service.delete_book_cover(
            db=db,
            book_id=book_id
        )
        
        if success:
            return {"message": "Book cover deleted successfully"}
        else:
            raise HTTPException(status_code=404, detail="Book cover not found")
            
    except Exception as e:
        logger.error(f"Failed to delete book cover: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete book cover")


@router.get("/{book_id}/info", response_model=BookCoverUploadResponse)
async def get_book_cover_info(
    book_id: int,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """
    Get book cover information
    
    Available to all authenticated users.
    
    Args:
        book_id: ID of the book
    """
    try:
        from server.book.services.book_cover_service import BookCoverService
        cover_service = BookCoverService()
        
        # Get book
        book = await cover_service._get_book(db, book_id)
        if not book:
            raise HTTPException(status_code=404, detail="Book not found")
        
        if not book.cover_image_s3_key:
            raise HTTPException(status_code=404, detail="Book cover not found")
        
        return BookCoverUploadResponse(
            s3_key=book.cover_image_s3_key,
            filename=book.cover_image_filename,
            file_size=0,  # We don't store file size in the database
            book_id=book_id
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get book cover info: {e}")
        raise HTTPException(status_code=500, detail="Failed to get book cover info")
