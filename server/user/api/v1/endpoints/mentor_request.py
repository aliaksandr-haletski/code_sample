from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Sequence, Union
from fastapi_pagination import Page, add_pagination, paginate
from fastapi_pagination.utils import disable_installed_extensions_check
from uuid import UUID

disable_installed_extensions_check()

from server.user.schemas.mentor_request_schema import MentorRequestCreate, MentorRequestUpdate, MentorRequestRead
from server.user.services.mentor_request_service import MentorRequestService
from server.core.postgres.setup_db import get_session
from server.user.services.jwt_auth_service import jwt_auth
from server.user.decorators.student_required_decorator import student_required
from server.user.enums.user_enums import MentorRequestStatusEnum, UserTypeEnum

router = APIRouter()


@router.get("/", response_model=Page[MentorRequestRead])
async def read_mentor_requests(
    student_id: int = None,
    mentor_id: int = None,
    status: str = None,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Get all mentor requests with optional filters"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None

    # Show requests where user is student or mentor, or unassigned requests
    requests = await MentorRequestService.get_multi(
        db,
        current_user_id=current_user_id,
        student_id=student_id,
        mentor_id=mentor_id,
        status=status
    )
    
    return paginate(requests)


@router.get("/{request_id}", response_model=MentorRequestRead)
async def read_mentor_request(
    request_id: Union[int, UUID],
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Get specific mentor request"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None

    request = await MentorRequestService.get(db, current_user_id=current_user_id, request_id=request_id)
    if not request:
        raise HTTPException(status_code=404, detail="Mentor request not found")
    
    return request


@router.post("/", response_model=MentorRequestRead)
async def create_mentor_request(
    request_in: MentorRequestCreate,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Create a new mentor request"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None

    # Set student_id if not provided or validate if provided
    request_data = request_in.model_dump()
    
    if not request_data.get("student_id"):
        # If student_id is not provided, use current user's ID
        request_data["student_id"] = current_user_id
    else:
        # If student_id is provided, check permissions
        # Only admins can create requests for other users
        if current_user.type_.value != UserTypeEnum.admin.value and request_data["student_id"] != current_user_id:
            raise HTTPException(
                status_code=403, 
                detail="Only admins can create mentor requests for other users"
            )

    try:
        return await MentorRequestService.create(db, MentorRequestCreate(**request_data))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/{request_id}", response_model=MentorRequestRead)
async def update_mentor_request(
    request_id: Union[int, UUID],
    request_in: MentorRequestUpdate,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Update a mentor request"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None

    request = await MentorRequestService.get(db, current_user_id=current_user_id, request_id=request_id)
    if not request:
        raise HTTPException(status_code=404, detail="Mentor request not found")
    
    # Only admins, the student who created the request, or the mentor can update it
    if (current_user.type_.value != UserTypeEnum.admin.value and 
        current_user_id != request.student_id and 
        current_user_id != request.mentor_id):
        raise HTTPException(status_code=403, detail="Only admins, the student, or the mentor can update this request")
    
    return await MentorRequestService.update(db, request, request_in)


@router.delete("/{request_id}", response_model=MentorRequestRead)
async def delete_mentor_request(
    request_id: Union[int, UUID],
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Delete a mentor request"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None

    request = await MentorRequestService.get(db, current_user_id=current_user_id, request_id=request_id)
    if not request:
        raise HTTPException(status_code=404, detail="Mentor request not found")
    
    # Only admins or the student who created the request can delete it
    if current_user.type_.value != UserTypeEnum.admin.value and current_user_id != request.student_id:
        raise HTTPException(status_code=403, detail="Only admins or the student can delete this request")
    
    return await MentorRequestService.remove(db, request_id)


@router.post("/{request_id}/accept", response_model=MentorRequestRead)
async def accept_mentor_request(
    request_id: Union[int, UUID],
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Accept a mentor request (mentor only)"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None

    request = await MentorRequestService.get(db, current_user_id=current_user_id, request_id=request_id)
    if not request:
        raise HTTPException(status_code=404, detail="Mentor request not found")
    
    # Only the mentor can accept the request
    if request.mentor_id is not None and current_user_id != request.mentor_id:
        raise HTTPException(status_code=403, detail="Only the mentor can accept this request")
    
    try:
        return await MentorRequestService.accept_request(db, request_id, current_user_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{request_id}/reject", response_model=MentorRequestRead)
async def reject_mentor_request(
    request_id: Union[int, UUID],
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Reject a mentor request (mentor only)"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None

    request = await MentorRequestService.get(db, current_user_id=current_user_id, request_id=request_id)
    if not request:
        raise HTTPException(status_code=404, detail="Mentor request not found")
    
    # Only the mentor can reject the request
    if current_user_id != request.mentor_id:
        raise HTTPException(status_code=403, detail="Only the mentor can reject this request")
    
    try:
        return await MentorRequestService.reject_request(db, request_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/my/requests", response_model=Page[MentorRequestRead])
async def get_my_requests(
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Get current user's mentor requests (as student)"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None

    requests = await MentorRequestService.get_my_requests(db, current_user_id)
    return paginate(requests)


@router.get("/my/pending", response_model=Page[MentorRequestRead])
async def get_my_pending_requests(
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Get pending mentor requests for current user (as mentor)"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None

    requests = await MentorRequestService.get_my_pending_requests(db, current_user_id)
    return paginate(requests)


@router.get("/unassigned/", response_model=Page[MentorRequestRead])
async def read_unassigned_mentor_requests(
    status: str = MentorRequestStatusEnum.pending.value,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Get mentor requests without assigned mentor (available for any mentor to accept)"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None

    # Only mentors and admins can see unassigned requests
    if current_user.type_.value not in [UserTypeEnum.mentor.value, UserTypeEnum.admin.value]:
        raise HTTPException(
            status_code=403, 
            detail="Only mentors and administrators can view unassigned mentor requests"
        )

    # Get unassigned requests (mentor_id is null)
    requests = await MentorRequestService.get_unassigned(
        db,
        status=status
    )
    
    return paginate(requests)


add_pagination(router)
