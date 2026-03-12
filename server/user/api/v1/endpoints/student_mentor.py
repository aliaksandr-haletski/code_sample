from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Sequence, Union
from fastapi_pagination import Page, add_pagination, paginate
from fastapi_pagination.utils import disable_installed_extensions_check
from uuid import UUID

disable_installed_extensions_check()

from server.user.schemas.student_mentor_schema import StudentMentorCreate, StudentMentorUpdate, StudentMentorRead, StudentMentorWithMentorSummary, StudentMentorWithStudentSummary
from server.user.services.student_mentor_service import StudentMentorService
from server.core.postgres.setup_db import get_session
from server.user.services.jwt_auth_service import jwt_auth
from server.user.decorators.student_required_decorator import student_required
from server.user.enums.user_enums import UserTypeEnum

router = APIRouter()


@router.get("/", response_model=Page[StudentMentorRead])
async def read_student_mentors(
    student_id: int = None,
    mentor_id: int = None,
    is_active: bool = None,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Get all student-mentor relationships with optional filters"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None

    # Show relationships where user is student or mentor
    relationships = await StudentMentorService.get_multi(
        db,
        current_user_id=current_user_id,
        student_id=student_id,
        mentor_id=mentor_id,
        is_active=is_active
    )
    
    return paginate(relationships)


@router.get("/{relationship_id}", response_model=StudentMentorRead)
async def read_student_mentor(
    relationship_id: int,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Get specific student-mentor relationship"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None

    relationship = await StudentMentorService.get(db, current_user_id=current_user_id, relationship_id=relationship_id)
    if not relationship:
        raise HTTPException(status_code=404, detail="Student-mentor relationship not found")
    
    return relationship


@router.post("/", response_model=StudentMentorRead)
async def create_student_mentor(
    relationship_in: StudentMentorCreate,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Create a new student-mentor relationship"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None

    # Only admins or the mentor can create relationships
    if current_user.type_.value != UserTypeEnum.admin.value and current_user_id != relationship_in.mentor_id:
        raise HTTPException(status_code=403, detail="Only admins or the mentor can create relationships")

    return await StudentMentorService.create(db, relationship_in)


@router.put("/{relationship_id}", response_model=StudentMentorRead)
async def update_student_mentor(
    relationship_id: int,
    relationship_in: StudentMentorUpdate,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Update a student-mentor relationship"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None

    relationship = await StudentMentorService.get(db, current_user_id=current_user_id, relationship_id=relationship_id)
    if not relationship:
        raise HTTPException(status_code=404, detail="Student-mentor relationship not found")
    
    # Only admins, the mentor, or the student can update the relationship
    if (current_user.type_.value != UserTypeEnum.admin.value and 
        current_user_id != relationship.mentor_id and 
        current_user_id != relationship.student_id):
        raise HTTPException(status_code=403, detail="Only admins, the mentor, or the student can update this relationship")
    
    return await StudentMentorService.update(db, relationship, relationship_in)


@router.delete("/{relationship_id}", response_model=StudentMentorRead)
async def delete_student_mentor(
    relationship_id: int,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Delete a student-mentor relationship"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None

    relationship = await StudentMentorService.get(db, current_user_id=current_user_id, relationship_id=relationship_id)
    if not relationship:
        raise HTTPException(status_code=404, detail="Student-mentor relationship not found")
    
    # Only admins or the mentor can delete relationships
    if current_user.type_.value != UserTypeEnum.admin.value and current_user_id != relationship.mentor_id:
        raise HTTPException(status_code=403, detail="Only admins or the mentor can delete relationships")
    
    return await StudentMentorService.remove(db, relationship_id)


@router.post("/{relationship_id}/remove-student", response_model=StudentMentorRead)
async def remove_student_from_mentor(
    relationship_id: int,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Remove a student from mentor's list (set relationship inactive and send email notification)"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None

    # Get relationship without access restrictions first
    relationship = await StudentMentorService.get_by_id(db, relationship_id=relationship_id)
    if not relationship:
        raise HTTPException(status_code=404, detail="Student-mentor relationship not found")
    
    # Only the mentor can remove students from their list
    if current_user_id != relationship.mentor_id:
        raise HTTPException(status_code=403, detail="You can only remove students from your own mentor relationships")
    
    # Check if relationship is already inactive
    if not relationship.is_active:
        raise HTTPException(status_code=400, detail="Student-mentor relationship is already inactive")
    
    return await StudentMentorService.remove_student_from_mentor(db, relationship, current_user)


@router.get("/my/mentors", response_model=Page[StudentMentorWithMentorSummary])
async def get_my_mentors(
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Get current user's mentors with mentor details"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None

    relationships = await StudentMentorService.get_my_mentors(db, current_user_id)
    return paginate(relationships)


@router.get("/my/students", response_model=Page[StudentMentorWithStudentSummary])
async def get_my_students(
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Get current user's students with student details (if they are a mentor)"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None

    relationships = await StudentMentorService.get_my_students(db, current_user_id)
    return paginate(relationships)


add_pagination(router)
