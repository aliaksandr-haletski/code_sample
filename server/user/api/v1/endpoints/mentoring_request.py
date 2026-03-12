from fastapi import APIRouter, Depends, HTTPException, Body, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Sequence, Union
from fastapi_pagination import Page, add_pagination, paginate, pagination_ctx
from fastapi_pagination.utils import disable_installed_extensions_check
from uuid import UUID

disable_installed_extensions_check()

from server.user.schemas.mentoring_request_schema import MentoringRequestCreate, MentoringRequestUpdate, MentoringRequestRead
from server.user.services.mentoring_request_service import MentoringRequestService
from server.core.postgres.setup_db import get_session
from server.user.services.jwt_auth_service import jwt_auth
from server.user.decorators.admin_required_decorator import get_admin_user
from server.user.enums.user_enums import MentoringRequestStatusEnum, UserTypeEnum

router = APIRouter()


@router.get("/", response_model=Page[MentoringRequestRead])
async def read_mentoring_requests(
    user_id: int = None,
    status: str = None,
    sort_by: str = Query("created_at", description="Sort field: 'created_at', 'updated_at', 'status', 'title'"),
    sort_order: str = Query("desc", description="Sort order: 'asc' or 'desc'"),
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Get all mentoring requests with optional filters and sorting"""
    # Validate sort parameters
    allowed_sort_fields = ["created_at", "updated_at", "status", "title"]
    if sort_by not in allowed_sort_fields:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid sort field. Allowed: {', '.join(allowed_sort_fields)}"
        )
    
    if sort_order not in ["asc", "desc"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid sort order. Use 'asc' or 'desc'"
        )

    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None
    is_admin = current_user.type_ == UserTypeEnum.admin if current_user else False

    # Show requests based on user permissions
    requests = await MentoringRequestService.get_multi(
        db,
        current_user_id=current_user_id,
        user_id=user_id,
        status=status,
        is_admin=is_admin,
        sort_by=sort_by,
        sort_order=sort_order
    )
    
    return paginate(requests)


@router.get("/{request_id}", response_model=MentoringRequestRead)
async def read_mentoring_request(
    request_id: Union[int, UUID],
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Get a specific mentoring request"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None
    is_admin = current_user.type_ == UserTypeEnum.admin if current_user else False

    request = await MentoringRequestService.get(
        db,
        current_user_id=current_user_id,
        request_id=request_id,
        is_admin=is_admin
    )
    
    if not request:
        raise HTTPException(status_code=404, detail="Mentoring request not found")
    
    return request


@router.post("/", response_model=MentoringRequestRead)
async def create_mentoring_request(
    request: MentoringRequestCreate,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Create a new mentoring request"""
    current_user = user_permissions.get("user")
    
    # Set the user_id to current user
    request.user_id = current_user.id
    
    try:
        db_obj = await MentoringRequestService.create(db, obj_in=request)
        return db_obj
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/{request_id}", response_model=MentoringRequestRead)
async def update_mentoring_request(
    request_id: Union[int, UUID],
    request: MentoringRequestUpdate,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Update a mentoring request"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None

    db_obj = await MentoringRequestService.get(
        db,
        current_user_id=current_user_id,
        request_id=request_id,
        is_admin=False  # Users can only update their own requests
    )
    
    if not db_obj:
        raise HTTPException(status_code=404, detail="Mentoring request not found")
    
    # Only allow updating if status is pending
    if db_obj.status.value != MentoringRequestStatusEnum.pending.value:
        raise HTTPException(status_code=400, detail="Cannot update request that is not pending")
    
    updated_obj = await MentoringRequestService.update(db, db_obj=db_obj, obj_in=request)
    return updated_obj


@router.delete("/{request_id}")
async def delete_mentoring_request(
    request_id: Union[int, UUID],
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Delete a mentoring request"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None

    db_obj = await MentoringRequestService.get(
        db,
        current_user_id=current_user_id,
        request_id=request_id,
        is_admin=False  # Users can only delete their own requests
    )
    
    if not db_obj:
        raise HTTPException(status_code=404, detail="Mentoring request not found")
    
    # Only allow deleting if status is pending
    if db_obj.status.value != MentoringRequestStatusEnum.pending.value:
        raise HTTPException(status_code=400, detail="Cannot delete request that is not pending")
    
    await MentoringRequestService.remove(db, request_id=request_id)
    return {"message": "Mentoring request deleted successfully"}


# Admin endpoints for approving/rejecting requests
@router.post("/{request_id}/approve", response_model=MentoringRequestRead)
async def approve_mentoring_request(
    request_id: Union[int, UUID],
    request: dict = Body(default={}),
    db: AsyncSession = Depends(get_session),
    admin_user=Depends(get_admin_user)
):
    """Approve a mentoring request and change user type to mentor (admin only)"""
    db_obj = await MentoringRequestService.get(
        db, 
        request_id=request_id,
        is_admin=True
    )
    
    if not db_obj:
        raise HTTPException(status_code=404, detail="Mentoring request not found")

    if db_obj.status.value != MentoringRequestStatusEnum.pending.value:
        raise HTTPException(status_code=400, detail="Can only approve pending requests")
    
    try:
        approved_obj = await MentoringRequestService.approve_request(
            db, 
            request_id=request_id,
            admin_notes=request.get("admin_notes")
        )
        return approved_obj
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{request_id}/reject", response_model=MentoringRequestRead)
async def reject_mentoring_request(
    request_id: Union[int, UUID],
    request: dict = Body(default={}),
    db: AsyncSession = Depends(get_session),
    admin_user=Depends(get_admin_user)
):
    """Reject a mentoring request (admin only)"""
    db_obj = await MentoringRequestService.get(
        db, 
        request_id=request_id,
        is_admin=True
    )
    
    if not db_obj:
        raise HTTPException(status_code=404, detail="Mentoring request not found")
    
    if db_obj.status.value != MentoringRequestStatusEnum.pending.value:
        raise HTTPException(status_code=400, detail="Can only reject pending requests")
    
    rejected_obj = await MentoringRequestService.reject_request(
        db, 
        request_id=request_id,
        admin_notes=request.get("admin_notes")
    )
    return rejected_obj


add_pagination(router)
