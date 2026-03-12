import logging
from typing import Optional, List
from datetime import date, datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi_pagination import Page, add_pagination, paginate
from fastapi_pagination.utils import disable_installed_extensions_check

disable_installed_extensions_check()

from server.user.schemas.daily_survey_schema import DailySurveyCreate, DailySurveyUpdate, DailySurveyRead, DailySurveyStats
from server.user.services.survey_service import DailySurveyService, is_survey_editable
from server.core.postgres.setup_db import get_session
from server.user.services.jwt_auth_service import jwt_auth
from server.user.enums.user_enums import UserTypeEnum

logger = logging.getLogger(__name__)
router = APIRouter()


def check_user_access(user_permissions: dict) -> int:
    """Check if user is authenticated and return user ID"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None
    
    if not current_user_id:
        raise HTTPException(status_code=401, detail="User not authenticated")
    
    return current_user_id


async def load_user_relationships(db: AsyncSession, user):
    """Load user relationships for role checking"""
    from sqlalchemy.orm import selectinload
    from sqlalchemy import select
    from server.user.models.user import User
    
    # Load both relationships in one query
    query = select(User).options(
        selectinload(User.mentor_relationships),
        selectinload(User.student_relationships)
    ).where(User.id == user.id)
    
    result = await db.execute(query)
    user_with_relationships = result.scalar_one()
    
    # Set the loaded flags manually
    user_with_relationships._mentor_relationships_loaded = True
    user_with_relationships._student_relationships_loaded = True
    
    return user_with_relationships


async def check_daily_survey_access(db: AsyncSession, user_permissions: dict, student_id: Optional[int] = None) -> int:
    """Check access to daily surveys and return user ID to use"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None
    
    if not current_user_id:
        raise HTTPException(status_code=401, detail="User not authenticated")
    
    # Load user relationships for role checking
    current_user = await load_user_relationships(db, current_user)
    
    # If no student_id provided, return current user's ID
    if student_id is None:
        return current_user_id
    
    # If student_id is provided, check access based on role
    else:
        # Students can access their own data
        if current_user.is_student and student_id == current_user_id:
            return student_id
        
        # Mentors can access their students' data
        elif current_user.is_mentor:
            # Validate that the student is actually mentored by this mentor
            from server.user.services.survey_service import DailySurveyService
            is_valid_relationship = await DailySurveyService.validate_mentor_student_relationship(
                db, current_user_id, student_id
            )
            
            if not is_valid_relationship:
                raise HTTPException(
                    status_code=403,
                    detail="Access denied. You are not mentoring this student."
                )
            
            return student_id
        
        # Admins can access any data
        elif current_user.type_.value == UserTypeEnum.admin.value:
            return student_id
        
        else:
            raise HTTPException(
                status_code=403, 
                detail="Access denied. You can only access your own data or data of students you mentor."
            )


@router.get("/current", response_model=DailySurveyRead)
async def get_current_daily_survey(
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Get or create current user's daily survey for today"""
    # Check if user is authenticated
    current_user_id = check_user_access(user_permissions)
    
    # Get or create today's survey
    survey = await DailySurveyService.get_or_create_current_survey(db, current_user_id)
    
    return survey


@router.get("/", response_model=Page[DailySurveyRead])
async def read_daily_surveys(
    date_from: Optional[date] = Query(None, description="Filter surveys from this date (YYYY-MM-DD)"),
    date_to: Optional[date] = Query(None, description="Filter surveys to this date (YYYY-MM-DD)"),
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Get current user's daily surveys"""
    # Check if user is authenticated
    current_user_id = check_user_access(user_permissions)
    
    # Get user's own surveys
    surveys = await DailySurveyService.get_multi(
        db=db,
        user_id=current_user_id,
        date_from=date_from,
        date_to=date_to
    )
    
    return paginate(surveys)


@router.get("/stats", response_model=DailySurveyStats)
async def get_daily_survey_statistics(
    start_date: date = Query(..., description="Start date for statistics (YYYY-MM-DD)"),
    end_date: date = Query(..., description="End date for statistics (YYYY-MM-DD)"),
    student_id: Optional[int] = Query(None, description="Student ID (required for mentors)"),
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Get daily survey statistics for a date range"""
    # Check access and get user ID to use
    target_user_id = await check_daily_survey_access(db, user_permissions, student_id)
    
    # Validate date range
    if start_date > end_date:
        raise HTTPException(
            status_code=400, 
            detail="Start date must be before or equal to end date"
        )
    
    # Get statistics
    stats_data = await DailySurveyService.get_statistics(
        db, target_user_id, start_date, end_date
    )
    
    return DailySurveyStats(**stats_data)


@router.get("/{survey_id}", response_model=DailySurveyRead)
async def read_daily_survey(
    survey_id: int,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Get specific daily survey by ID"""
    # Check if user is a student
    current_user_id = check_user_access(user_permissions)
    
    survey = await DailySurveyService.get_by_id(db, survey_id)
    
    if not survey:
        raise HTTPException(status_code=404, detail="Daily survey not found")
    
    # Check if user owns this survey
    if survey.user_id != current_user_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    return survey


@router.post("/", response_model=DailySurveyRead)
async def create_daily_survey(
    survey_in: DailySurveyCreate,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Create new daily survey or return existing one for today"""
    # Check if user is a student
    current_user_id = check_user_access(user_permissions)
    
    # Get or create today's survey
    survey = await DailySurveyService.get_or_create_current_survey(db, current_user_id)
    
    # If survey already exists, update it with provided data
    if survey.faithful is None and survey.available is None and survey.intentional is None and survey.trustworthy is None and survey.helpful is None:
        # Survey is empty, update with provided data
        update_data = survey_in.model_dump(exclude_unset=True)
        
        # Check if any FAITH field is being updated
        faith_fields = ['faithful', 'available', 'intentional', 'trustworthy', 'helpful']
        has_faith_update = any(field in update_data for field in faith_fields)
        
        # Set submitted_at to now if any FAITH field is being updated
        if has_faith_update:
            from datetime import datetime, timezone
            update_data['submitted_at'] = datetime.now(timezone.utc)
        
        survey = await DailySurveyService.update(db, survey, update_data)
    
    return survey


@router.patch("/{survey_id}", response_model=DailySurveyRead)
async def update_daily_survey(
    survey_id: int,
    survey_in: DailySurveyUpdate,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Update daily survey"""
    # Check if user is a student
    current_user_id = check_user_access(user_permissions)
    
    survey = await DailySurveyService.get_by_id(db, survey_id)
    
    if not survey:
        raise HTTPException(status_code=404, detail="Daily survey not found")
    
    # Check if user owns this survey
    if survey.user_id != current_user_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Check if survey can be edited (only today's survey can be edited)
    if not is_survey_editable(survey.date.date(), 'daily'):
        raise HTTPException(
            status_code=403, 
            detail="Daily surveys can only be edited on the same day they were created"
        )
    
    # Update survey
    update_data = survey_in.model_dump(exclude_unset=True)
    
    # Check if any FAITH field is being updated
    faith_fields = ['faithful', 'available', 'intentional', 'trustworthy', 'helpful']
    has_faith_update = any(field in update_data for field in faith_fields)
    
    # Set submitted_at to now if any FAITH field is being updated
    if has_faith_update:
        from datetime import datetime, timezone
        update_data['submitted_at'] = datetime.now(timezone.utc)
    
    updated_survey = await DailySurveyService.update(db, survey, update_data)
    
    return updated_survey


@router.delete("/{survey_id}")
async def delete_daily_survey(
    survey_id: int,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Delete daily survey"""
    # Check if user is authenticated
    current_user_id = check_user_access(user_permissions)
    
    survey = await DailySurveyService.get_by_id(db, survey_id)
    
    if not survey:
        raise HTTPException(status_code=404, detail="Daily survey not found")
    
    # Check if user owns this survey
    if survey.user_id != current_user_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Delete survey
    success = await DailySurveyService.delete(db, survey_id)
    
    if not success:
        raise HTTPException(status_code=500, detail="Failed to delete survey")
    
    return {"message": "Daily survey deleted successfully"}


add_pagination(router)
