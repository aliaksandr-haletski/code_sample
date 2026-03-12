from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from server.core.postgres.setup_db import get_session
from server.user.services.reader_settings_service import ReaderSettingsService
from server.user.schemas.user_schema import ReaderSettingsCreate, ReaderSettingsUpdate, ReaderSettingsRead
from server.user.services.jwt_auth_service import jwt_auth

router = APIRouter()


@router.get("/", response_model=ReaderSettingsRead)
async def get_reader_settings(
    user_permissions: dict = Depends(jwt_auth),
    db: AsyncSession = Depends(get_session)
):
    """Get current user's reader settings"""
    try:
        user = user_permissions.get("user")
        if not user:
            raise HTTPException(status_code=401, detail="User not found in token")
        
        current_user_id = user.id
        settings = await ReaderSettingsService.get_or_create_default_settings(db, current_user_id)
        return settings
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get reader settings: {str(e)}"
        )


@router.post("/", response_model=ReaderSettingsRead)
async def create_reader_settings(
    settings_data: ReaderSettingsCreate,
    user_permissions: dict = Depends(jwt_auth),
    db: AsyncSession = Depends(get_session)
):
    """Create reader settings for current user"""
    try:
        user = user_permissions.get("user")
        if not user:
            raise HTTPException(status_code=401, detail="User not found in token")
        
        current_user_id = user.id
        settings = await ReaderSettingsService.create_user_settings(db, current_user_id, settings_data)
        return settings
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create reader settings: {str(e)}"
        )


@router.patch("/", response_model=ReaderSettingsRead)
async def update_reader_settings(
    settings_data: ReaderSettingsUpdate,
    user_permissions: dict = Depends(jwt_auth),
    db: AsyncSession = Depends(get_session)
):
    """Update current user's reader settings"""
    try:
        user = user_permissions.get("user")
        if not user:
            raise HTTPException(status_code=401, detail="User not found in token")
        
        current_user_id = user.id
        settings = await ReaderSettingsService.update_user_settings(db, current_user_id, settings_data)
        return settings
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update reader settings: {str(e)}"
        )


@router.delete("/")
async def delete_reader_settings(
    user_permissions: dict = Depends(jwt_auth),
    db: AsyncSession = Depends(get_session)
):
    """Delete current user's reader settings"""
    try:
        user = user_permissions.get("user")
        if not user:
            raise HTTPException(status_code=401, detail="User not found in token")
        
        current_user_id = user.id
        deleted = await ReaderSettingsService.delete_user_settings(db, current_user_id)
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Reader settings not found"
            )
        return {"message": "Reader settings deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete reader settings: {str(e)}"
        )
