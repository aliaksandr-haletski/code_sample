from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from server.core.postgres.setup_db import get_session
from server.user.services.jwt_auth_service import jwt_auth
from server.book.services.chapter_progress_service import ChapterProgressService
from server.book.schemas.book_schema import ChapterProgressCreate, ChapterProgressUpdate, ChapterProgressRead

router = APIRouter()


@router.post("/", response_model=ChapterProgressRead)
async def create_chapter_progress(
    progress_data: ChapterProgressCreate,
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """Create or update chapter progress"""
    try:
        current_user = user_permissions.get("user")
        if not current_user:
            raise HTTPException(status_code=401, detail="User not authenticated")
        
        progress = await ChapterProgressService.create_or_update_progress(
            session, current_user.id, progress_data
        )
        return progress
    except HTTPException:
        raise
    except IntegrityError as e:
        # Check if it's a unique constraint violation
        if "uq_user_book_chapter_progress" in str(e) or "duplicate key value violates unique constraint" in str(e):
            raise HTTPException(
                status_code=409, 
                detail="Chapter progress already exists for this user, book, and chapter"
            )
        else:
            raise HTTPException(status_code=400, detail="Database integrity error")
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/", response_model=List[ChapterProgressRead])
async def get_chapter_progress(
    book_id: Optional[int] = Query(None, description="Filter by book ID"),
    chapter_id: Optional[int] = Query(None, description="Filter by chapter ID"),
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """Get chapter progress with optional filters"""
    try:
        current_user = user_permissions.get("user")
        if not current_user:
            raise HTTPException(status_code=401, detail="User not authenticated")
        
        # If both book_id and chapter_id are provided, get specific progress
        if book_id and chapter_id:
            progress = await ChapterProgressService.get_progress(
                session, current_user.id, book_id, chapter_id
            )
            return [progress] if progress else []
        
        # If only book_id is provided, get all progress for that book
        elif book_id:
            progress_list = await ChapterProgressService.get_book_progress(
                session, current_user.id, book_id
            )
            return progress_list
        
        # If no filters provided, return empty list (or could return all user's progress)
        else:
            return []
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.patch("/{progress_id}/", response_model=ChapterProgressRead)
async def update_chapter_progress(
    progress_id: int,
    update_data: ChapterProgressUpdate,
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """Update chapter progress"""
    try:
        current_user = user_permissions.get("user")
        if not current_user:
            raise HTTPException(status_code=401, detail="User not authenticated")
        
        progress = await ChapterProgressService.update_progress(
            session, progress_id, current_user.id, update_data
        )
        return progress
    except ValueError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/{progress_id}/")
async def delete_chapter_progress(
    progress_id: int,
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """Delete chapter progress"""
    try:
        current_user = user_permissions.get("user")
        if not current_user:
            raise HTTPException(status_code=401, detail="User not authenticated")
        
        success = await ChapterProgressService.delete_progress(
            session, progress_id, current_user.id
        )
        return {"message": "Chapter progress deleted successfully"}
    except ValueError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/mark-read/", response_model=ChapterProgressRead)
async def mark_chapter_as_read(
    book_id: int = Query(..., description="Book ID"),
    chapter_id: int = Query(..., description="Chapter ID"),
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """Mark a chapter as read"""
    try:
        current_user = user_permissions.get("user")
        if not current_user:
            raise HTTPException(status_code=401, detail="User not authenticated")
        
        progress = await ChapterProgressService.mark_chapter_as_read(
            session, current_user.id, book_id, chapter_id
        )
        return progress
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/mark-unread/", response_model=ChapterProgressRead)
async def mark_chapter_as_unread(
    book_id: int = Query(..., description="Book ID"),
    chapter_id: int = Query(..., description="Chapter ID"),
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """Mark a chapter as unread"""
    try:
        current_user = user_permissions.get("user")
        if not current_user:
            raise HTTPException(status_code=401, detail="User not authenticated")
        
        progress = await ChapterProgressService.mark_chapter_as_unread(
            session, current_user.id, book_id, chapter_id
        )
        return progress
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
