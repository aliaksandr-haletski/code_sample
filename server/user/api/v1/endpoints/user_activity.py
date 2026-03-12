from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, List
from datetime import date, timedelta
from fastapi_pagination import Page, paginate, add_pagination
from fastapi_pagination.utils import disable_installed_extensions_check

disable_installed_extensions_check()

from server.user.schemas.user_activity_schema import UserActivityRead, UserActivityWithUserRead
from server.user.services.user_activity_service import UserActivityService
from server.user.services.student_mentor_service import StudentMentorService
from server.core.postgres.setup_db import get_session
from server.user.services.jwt_auth_service import jwt_auth
from server.user.enums.user_enums import UserTypeEnum

router = APIRouter()


@router.get("/my/", response_model=Page[UserActivityRead])
async def get_my_activity(
    start_date: Optional[date] = Query(None, description="Start date for activity range (YYYY-MM-DD)"),
    end_date: Optional[date] = Query(None, description="End date for activity range (YYYY-MM-DD)"),
    is_active: Optional[bool] = Query(None, description="Filter by activity status"),
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """Get current user's activity history"""
    current_user = user_permissions.get("user")
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    # Set default date range if not provided (last 30 days)
    if not start_date:
        start_date = date.today() - timedelta(days=30)
    if not end_date:
        end_date = date.today()
    
    # Get user activity for the specified range
    activities = await UserActivityService.get_user_activity_range(
        db=session,
        user_id=current_user.id,
        start_date=start_date,
        end_date=end_date
    )
    
    # Filter by is_active if specified
    if is_active is not None:
        activities = [activity for activity in activities if activity.is_active == is_active]
    
    return paginate(activities)


@router.get("/student/{student_id}/", response_model=Page[UserActivityRead])
async def get_student_activity(
    student_id: int,
    start_date: Optional[date] = Query(None, description="Start date for activity range (YYYY-MM-DD)"),
    end_date: Optional[date] = Query(None, description="End date for activity range (YYYY-MM-DD)"),
    is_active: Optional[bool] = Query(None, description="Filter by activity status"),
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """Get student's activity history (for mentors)"""
    current_user = user_permissions.get("user")
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    # Check if current user is admin or mentor of the student
    if current_user.type_.value != UserTypeEnum.admin.value:
        # Check if current user is an active mentor of the student
        relationship = await StudentMentorService.get_active_mentor_relationship(
            db=session,
            mentor_id=current_user.id,
            student_id=student_id
        )
        if not relationship:
            raise HTTPException(
                status_code=403, 
                detail="Access denied. You are not the mentor of this student or the relationship is not active."
            )
    
    # Set default date range if not provided (last 30 days)
    if not start_date:
        start_date = date.today() - timedelta(days=30)
    if not end_date:
        end_date = date.today()
    
    # Get student activity for the specified range
    activities = await UserActivityService.get_user_activity_range(
        db=session,
        user_id=student_id,
        start_date=start_date,
        end_date=end_date
    )
    
    # Filter by is_active if specified
    if is_active is not None:
        activities = [activity for activity in activities if activity.is_active == is_active]
    
    return paginate(activities)


@router.get("/my/today/", response_model=UserActivityRead)
async def get_my_activity_today(
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """Get current user's activity for today"""
    current_user = user_permissions.get("user")
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    activity = await UserActivityService.get_user_activity_for_date(
        db=session,
        user_id=current_user.id,
        activity_date=date.today()
    )
    
    if not activity:
        raise HTTPException(status_code=404, detail="No activity record found for today")
    
    return activity


@router.get("/student/{student_id}/today/", response_model=UserActivityRead)
async def get_student_activity_today(
    student_id: int,
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """Get student's activity for today (for mentors)"""
    current_user = user_permissions.get("user")
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    # Check if current user is admin or mentor of the student
    if current_user.type_.value != UserTypeEnum.admin.value:
        # Check if current user is an active mentor of the student
        relationship = await StudentMentorService.get_active_mentor_relationship(
            db=session,
            mentor_id=current_user.id,
            student_id=student_id
        )
        if not relationship:
            raise HTTPException(
                status_code=403, 
                detail="Access denied. You are not the mentor of this student or the relationship is not active."
            )
    
    activity = await UserActivityService.get_user_activity_for_date(
        db=session,
        user_id=student_id,
        activity_date=date.today()
    )
    
    if not activity:
        raise HTTPException(status_code=404, detail="No activity record found for today")
    
    return activity


add_pagination(router)
