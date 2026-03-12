from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi_pagination import Page, paginate, add_pagination
from fastapi_pagination.utils import disable_installed_extensions_check

disable_installed_extensions_check()

from server.core.postgres.setup_db import get_session
from server.user.services.jwt_auth_service import jwt_auth
from server.book.services.reading_progress_service import ReadingProgressService
from server.book.schemas.book_schema import ReadingProgressCreate, ReadingProgressUpdate, ReadingProgressRead

router = APIRouter()


@router.post("/", response_model=ReadingProgressRead)
async def create_reading_progress(
    progress_data: ReadingProgressCreate,
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """Create a new reading progress entry"""
    try:
        current_user = user_permissions.get("user")
        if not current_user:
            raise HTTPException(status_code=401, detail="User not authenticated")
        
        progress = await ReadingProgressService.create_progress(
            session, current_user.id, progress_data
        )
        progress = await ReadingProgressService.get_progress_with_percentage(session, progress)
        return progress
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/my/", response_model=Page[ReadingProgressRead])
async def get_my_reading_progress(
    book_id: Optional[int] = Query(None, description="Filter by book ID"),
    is_completed: Optional[bool] = Query(None, description="Filter by completion status"),
    sort_by: str = Query("created_at", description="Sort field: 'read_at', 'created_at', 'updated_on', 'is_completed'"),
    sort_order: str = Query("desc", description="Sort order: 'asc' or 'desc'"),
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """Get current user's reading progress with optional filters"""
    try:
        current_user = user_permissions.get("user")
        progress = await ReadingProgressService.get_user_progress(
            session, current_user.id, book_id, is_completed, sort_by, sort_order
        )
        patched = [await ReadingProgressService.get_progress_with_percentage(session, p) for p in progress]
        return paginate(patched)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/mark-read/", response_model=ReadingProgressRead)
async def mark_as_read(
    book_id: int = Query(..., description="Book ID to mark as read"),
    notes: Optional[str] = Query(None, description="Optional notes"),
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """Mark reading progress for a book"""
    try:
        current_user = user_permissions.get("user")
        
        progress = await ReadingProgressService.mark_as_read(
            session, current_user.id, book_id, notes
        )
        progress = await ReadingProgressService.get_progress_with_percentage(session, progress)
        return progress
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.patch("/{progress_id}/", response_model=ReadingProgressRead)
async def update_reading_progress(
    progress_id: int,
    update_data: ReadingProgressUpdate,
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """Update a reading progress entry (partial update)"""
    try:
        current_user = user_permissions.get("user")
        progress = await ReadingProgressService.update_progress(
            session, progress_id, current_user.id, update_data
        )
        progress = await ReadingProgressService.get_progress_with_percentage(session, progress)
        return progress
    except ValueError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/student/{student_id}/", response_model=Page[ReadingProgressRead])
async def get_student_reading_progress(
    student_id: int,
    book_id: Optional[int] = Query(None, description="Filter by book ID"),
    is_completed: Optional[bool] = Query(None, description="Filter by completion status"),
    sort_by: str = Query("created_at", description="Sort field: 'read_at', 'created_at', 'updated_on', 'is_completed'"),
    sort_order: str = Query("desc", description="Sort order: 'asc' or 'desc'"),
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """
    Get reading progress for a student (mentor access only)
    
    Args:
        student_id: ID of the student whose progress to retrieve
        book_id: Optional filter by book ID
        is_completed: Optional filter by completion status
        sort_by: Sort field ('read_at', 'created_at', 'updated_on', 'is_completed')
        sort_order: Sort order ('asc' or 'desc')
        
    Returns:
        Paginated list of ReadingProgressRead objects for the student
    """
    try:
        current_user = user_permissions.get("user")
        if not current_user:
            raise HTTPException(status_code=401, detail="User not authenticated")
        
        progress = await ReadingProgressService.get_student_progress_for_mentor(
            session, current_user.id, student_id, book_id, is_completed, sort_by, sort_order
        )
        patched = [await ReadingProgressService.get_progress_with_percentage(session, p) for p in progress]
        return paginate(patched)
    except ValueError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/{progress_id}/")
async def delete_reading_progress(
    progress_id: int,
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """Delete a reading progress entry"""
    try:
        current_user = user_permissions.get("user")
        success = await ReadingProgressService.delete_progress(
            session, progress_id, current_user.id
        )
        return {"message": "Reading progress deleted successfully"}
    except ValueError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


add_pagination(router)
