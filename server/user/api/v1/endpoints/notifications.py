from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi_pagination import Page, add_pagination, paginate
from fastapi_pagination.utils import disable_installed_extensions_check

disable_installed_extensions_check()

from server.core.postgres.setup_db import get_session
from server.user.services.jwt_auth_service import jwt_auth
from server.user.schemas.notification_schema import (
    NotificationCreate, 
    NotificationUpdate, 
    NotificationRead
)
from server.user.services.notification_service import NotificationService

router = APIRouter()


@router.get("/", response_model=Page[NotificationRead])
async def get_notifications(
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth),
    is_read: Optional[bool] = Query(None, description="Filter by read status")
):
    """Get user's notifications with optional filtering and pagination"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id
    
    notifications = await NotificationService.get_user_notifications(
        db=db,
        user_id=current_user_id,
        is_read=is_read
    )
    
    return paginate(notifications)


@router.get("/unread-count", response_model=dict)
async def get_unread_count(
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Get count of unread notifications"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id
    
    count = await NotificationService.get_unread_count(db, current_user_id)
    
    return {"unread_count": count}


@router.get("/{notification_id}", response_model=NotificationRead)
async def get_notification(
    notification_id: int,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Get specific notification by ID"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id
    
    # Validate user access to the notification
    has_access = await NotificationService.validate_user_access(db, notification_id, current_user_id)
    if not has_access:
        raise HTTPException(status_code=404, detail="Notification not found")
    
    notification = await NotificationService.get_by_id(db, notification_id)
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")
    
    return notification


@router.post("/", response_model=NotificationRead)
async def create_notification(
    notification_data: NotificationCreate,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Create new notification"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id
    
    notification = await NotificationService.create(
        db=db,
        obj_in=notification_data,
        user_id=current_user_id
    )
    
    return notification


@router.post("/mark-all-read", response_model=dict)
async def mark_all_notifications_as_read(
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Mark all notifications as read"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id
    
    count = await NotificationService.mark_all_as_read(db, current_user_id)
    
    return {"message": f"Marked {count} notifications as read", "count": count}


@router.patch("/{notification_id}", response_model=NotificationRead)
async def update_notification(
    notification_id: int,
    notification_data: NotificationUpdate,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Update notification"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id
    
    # Validate user access to the notification
    has_access = await NotificationService.validate_user_access(db, notification_id, current_user_id)
    if not has_access:
        raise HTTPException(status_code=404, detail="Notification not found")
    
    notification = await NotificationService.get_by_id(db, notification_id)
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")
    
    updated_notification = await NotificationService.update(
        db=db,
        db_obj=notification,
        obj_in=notification_data
    )
    
    return updated_notification


@router.post("/{notification_id}/mark-read", response_model=NotificationRead)
async def mark_notification_as_read(
    notification_id: int,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Mark notification as read"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id
    
    notification = await NotificationService.mark_as_read(db, notification_id, current_user_id)
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")
    
    return notification


@router.delete("/{notification_id}", response_model=dict)
async def delete_notification(
    notification_id: int,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Delete notification (soft delete)"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id
    
    success = await NotificationService.delete(db, notification_id, current_user_id)
    if not success:
        raise HTTPException(status_code=404, detail="Notification not found")
    
    return {"message": "Notification deleted successfully"}


# Add pagination support
add_pagination(router)
