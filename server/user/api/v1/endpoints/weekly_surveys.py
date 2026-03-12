from typing import Optional, List
from uuid import UUID
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi_pagination import Page, add_pagination, paginate
from fastapi_pagination.utils import disable_installed_extensions_check

disable_installed_extensions_check()

from server.user.schemas.weekly_survey_schema import (
    WeeklySurveyCreate, 
    WeeklySurveyUpdate, 
    WeeklySurveyRead, 
    WeeklySurveyWithDetails,
    WeeklySurveyList
)
from server.user.schemas.survey_response_schema import SurveyResponseCreate, SurveyResponseList, SurveyResponseRead, SurveyResponseSubmit
from server.user.services.weekly_survey_service import WeeklySurveyService
from server.user.services.survey_response_service import SurveyResponseService
from server.core.postgres.setup_db import get_session
from server.user.services.jwt_auth_service import jwt_auth
from server.user.enums.user_enums import UserTypeEnum

router = APIRouter()


async def check_weekly_survey_access_and_get_user_id(db: AsyncSession, user_permissions: dict, student_id: Optional[int] = None) -> int:
    """Check access to weekly surveys and return user ID to use"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None
    
    if not current_user_id:
        raise HTTPException(status_code=401, detail="User not authenticated")
    
    # Mentors can access their students' surveys and it's their own surveys
    if current_user.type_.value == UserTypeEnum.mentor.value:
        # If no student_id is provided, return the current user's ID
        if student_id is None:
            return current_user_id
        
        # If student_id is the same as the current user's ID, return the current user's ID
        if student_id == current_user_id:
            return current_user_id
        
        # If student_id is provided, validate that the student is actually mentored by this mentor
        is_valid_relationship = await WeeklySurveyService.validate_mentor_student_relationship(
            db, current_user_id, student_id
        )
        
        if not is_valid_relationship:
            raise HTTPException(
                status_code=403,
                detail="Access denied. You are not mentoring this student."
            )
        
        return student_id
    
    # Admins can access any surveys
    elif current_user.type_.value == UserTypeEnum.admin.value:
        # If student_id is provided, return the student's ID
        if student_id is not None:
            return student_id
        return current_user_id

    # Users can only access their own surveys
    else:
        if student_id is None:
            return current_user_id

        if student_id != current_user_id:
            raise HTTPException(
                status_code=403,
                detail="Access denied. You can only access your own weekly surveys"
            )
        
        return student_id


@router.post("/", response_model=WeeklySurveyWithDetails)
async def create_weekly_survey(
    survey_data: WeeklySurveyCreate,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Create a new weekly survey with questions from templates"""
    # Only students can create surveys
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None
    
    if not current_user_id:
        raise HTTPException(status_code=401, detail="User not authenticated")
    
    if current_user.type_.value != UserTypeEnum.student.value:
        raise HTTPException(
            status_code=403, 
            detail="Only students can create weekly surveys"
        )
    
    # Create weekly survey with questions
    weekly_survey = await WeeklySurveyService.create_weekly_survey(
        db=db, 
        survey_data=survey_data, 
        user_id=current_user_id
    )
    
    return weekly_survey


@router.get("/current", response_model=WeeklySurveyWithDetails)
async def get_current_week_survey(
    student_id: Optional[int] = Query(None, description="Student ID (required for mentors)"),
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Get or create current week's survey for the user"""
    # Check access and get user ID to use
    target_user_id = await check_weekly_survey_access_and_get_user_id(db, user_permissions, student_id)
    
    # Get or create current week survey
    weekly_survey = await WeeklySurveyService.get_current_week_survey(db, target_user_id)
    
    if not weekly_survey:
        raise HTTPException(status_code=500, detail="Failed to create weekly survey")
    
    return weekly_survey


@router.get("/", response_model=Page[WeeklySurveyRead])
async def get_user_weekly_surveys(
    student_id: Optional[int] = Query(None, description="Student ID (required for mentors)"),
    limit: int = Query(10, ge=1, le=100, description="Number of surveys to return"),
    offset: int = Query(0, ge=0, description="Number of surveys to skip"),
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Get user's weekly surveys"""
    # Check access and get user ID to use
    target_user_id = await check_weekly_survey_access_and_get_user_id(db, user_permissions, student_id)
    
    # Get user surveys
    surveys = await WeeklySurveyService.get_user_surveys(
        db=db, 
        user_id=target_user_id, 
        limit=limit, 
        offset=offset
    )
    
    return paginate(surveys)


@router.get("/{survey_id}", response_model=WeeklySurveyWithDetails)
async def get_weekly_survey(
    survey_id: int,
    student_id: Optional[int] = Query(None, description="Student ID (required for mentors)"),
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Get specific weekly survey by ID"""
    # Check access and get user ID to use
    target_user_id = await check_weekly_survey_access_and_get_user_id(db, user_permissions, student_id)
    
    # Get survey
    survey = await WeeklySurveyService.get_by_id(db, survey_id)
    
    if not survey:
        raise HTTPException(status_code=404, detail="Weekly survey not found")
    
    # Check if user has access to this survey
    if survey.user_id != target_user_id:
        raise HTTPException(status_code=403, detail="Access denied. You don't have access to this survey")
    
    return survey


@router.put("/{survey_id}", response_model=WeeklySurveyWithDetails)
async def update_weekly_survey(
    survey_id: int,
    survey_data: WeeklySurveyUpdate,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Update weekly survey"""
    # Only students can update surveys
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None
    
    if not current_user_id:
        raise HTTPException(status_code=401, detail="User not authenticated")
    
    if current_user.type_.value != UserTypeEnum.student.value:
        raise HTTPException(
            status_code=403, 
            detail="Only students can update weekly surveys"
        )
    
    # Get survey
    survey = await WeeklySurveyService.get_by_id(db, survey_id)
    
    if not survey:
        raise HTTPException(status_code=404, detail="Weekly survey not found")
    
    # Check if user owns this survey
    if survey.user_id != current_user_id:
        raise HTTPException(status_code=403, detail="Access denied. You don't own this survey")
    
    # Update survey
    updated_survey = await WeeklySurveyService.update_weekly_survey(
        db, survey_id, survey_data
    )
    
    if not updated_survey:
        raise HTTPException(status_code=500, detail="Failed to update weekly survey")
    
    return updated_survey


@router.delete("/{survey_id}")
async def delete_weekly_survey(
    survey_id: int,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Delete weekly survey"""
    # Only students can delete surveys
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None
    
    if not current_user_id:
        raise HTTPException(status_code=401, detail="User not authenticated")
    
    if current_user.type_.value != UserTypeEnum.student.value:
        raise HTTPException(
            status_code=403, 
            detail="Only students can delete weekly surveys"
        )
    
    # Get survey
    survey = await WeeklySurveyService.get_by_id(db, survey_id)
    
    if not survey:
        raise HTTPException(status_code=404, detail="Weekly survey not found")
    
    # Check if user owns this survey
    if survey.user_id != current_user_id:
        raise HTTPException(status_code=403, detail="Access denied. You don't own this survey")
    
    # Delete survey
    success = await WeeklySurveyService.delete_weekly_survey(db, survey_id)
    
    if not success:
        raise HTTPException(status_code=500, detail="Failed to delete weekly survey")
    
    return {"message": "Weekly survey deleted successfully"}


@router.post("/{survey_id}/responses", response_model=List[SurveyResponseRead])
async def submit_survey_responses(
    survey_id: int,
    responses: List[SurveyResponseSubmit],
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Submit responses for a weekly survey"""
    # Only students can submit responses
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None
    
    if not current_user_id:
        raise HTTPException(status_code=401, detail="User not authenticated")
    
    # Get survey
    survey = await WeeklySurveyService.get_by_id(db, survey_id)
    
    if not survey:
        raise HTTPException(status_code=404, detail="Weekly survey not found")
    
    # user can submit only it's own responses
    if survey.user_id != current_user_id:
        raise HTTPException(status_code=403, detail="Access denied. You don't own this survey")
    
    # Submit responses
    try:
        # Convert SurveyResponseSubmit objects to dict for the service
        responses_dict = [response.model_dump() for response in responses]
        created_responses = await SurveyResponseService.submit_weekly_survey_responses(
            db, survey.id, current_user_id, responses_dict
        )
        
        # Mark survey as submitted
        await WeeklySurveyService.mark_survey_submitted(db, survey_id)
        
        return created_responses
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to submit responses: {str(e)}")


add_pagination(router)