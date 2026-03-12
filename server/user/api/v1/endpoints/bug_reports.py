from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from fastapi_pagination import Page, paginate
from fastapi_pagination.utils import disable_installed_extensions_check

disable_installed_extensions_check()

from server.user.schemas.bug_report_schema import (
    BugReportCreate,
    BugReportUpdate,
    BugReportRead,
    BugReportWithUser
)
from server.user.models.user import BugReport, User
from server.user.enums.user_enums import UserTypeEnum, BugReportStatusEnum, BugReportSeverityEnum
from server.core.postgres.setup_db import get_session
from server.user.services.jwt_auth_service import jwt_auth

router = APIRouter()


@router.post("/", response_model=BugReportRead)
async def create_bug_report(
    bug_report_data: BugReportCreate,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """
    Create a new bug report.
    Only authenticated users can create bug reports.
    """
    current_user = user_permissions.get("user")
    if not current_user:
        raise HTTPException(status_code=401, detail="User not authenticated")
    
    # Create bug report
    bug_report = BugReport(
        description=bug_report_data.description,
        severity=bug_report_data.severity.value,
        book_id=bug_report_data.book_id,
        chapter_id=bug_report_data.chapter_id,
        verse_id=bug_report_data.verse_id,
        user_id=current_user.id,
        status=BugReportStatusEnum.created.value
    )
    
    db.add(bug_report)
    await db.commit()
    await db.refresh(bug_report)
    
    return bug_report


@router.get("/", response_model=Page[BugReportRead])
async def list_bug_reports(
    status: Optional[BugReportStatusEnum] = Query(None, description="Filter by status"),
    book_id: Optional[int] = Query(None, description="Filter by book ID"),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(50, ge=1, le=100, description="Page size"),
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """
    List bug reports.
    Users can only see their own reports, admins can see all reports.
    """
    current_user = user_permissions.get("user")
    if not current_user:
        raise HTTPException(status_code=401, detail="User not authenticated")
    
    # Build query
    query = select(BugReport)
    
    # Apply filters based on user type
    if current_user.type_.value != UserTypeEnum.admin.value:
        # Regular users can only see their own reports
        query = query.where(BugReport.user_id == current_user.id)
    
    # Apply status filter if provided
    if status:
        query = query.where(BugReport.status == status.value)
    
    # Apply book_id filter if provided
    if book_id:
        query = query.where(BugReport.book_id == book_id)
    
    # Order by created_at descending
    query = query.order_by(BugReport.created_at.desc())
    
    # Execute query
    result = await db.execute(query)
    bug_reports = result.scalars().all()
    
    return paginate(bug_reports)


@router.get("/{bug_report_id}", response_model=BugReportRead)
async def get_bug_report(
    bug_report_id: int,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """
    Get a specific bug report by ID.
    Users can only access their own reports, admins can access any report.
    """
    current_user = user_permissions.get("user")
    if not current_user:
        raise HTTPException(status_code=401, detail="User not authenticated")
    
    # Get bug report
    result = await db.execute(select(BugReport).where(BugReport.id == bug_report_id))
    bug_report = result.scalar_one_or_none()
    
    if not bug_report:
        raise HTTPException(status_code=404, detail="Bug report not found")
    
    # Check access permissions
    if current_user.type_.value != UserTypeEnum.admin.value:
        # Regular users can only access their own reports
        if bug_report.user_id != current_user.id:
            raise HTTPException(status_code=403, detail="Access denied. You can only access your own bug reports")
    
    return bug_report


@router.patch("/{bug_report_id}", response_model=BugReportRead)
async def update_bug_report(
    bug_report_id: int,
    bug_report_data: BugReportUpdate,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """
    Update a bug report.
    Only admins can update bug reports (change status).
    Users cannot update their own reports.
    """
    current_user = user_permissions.get("user")
    if not current_user:
        raise HTTPException(status_code=401, detail="User not authenticated")
    
    # Only admins can update bug reports
    if current_user.type_.value != UserTypeEnum.admin.value:
        raise HTTPException(status_code=403, detail="Only admins can update bug reports")
    
    # Get bug report
    result = await db.execute(select(BugReport).where(BugReport.id == bug_report_id))
    bug_report = result.scalar_one_or_none()
    
    if not bug_report:
        raise HTTPException(status_code=404, detail="Bug report not found")
    
    # Update status if provided
    if bug_report_data.status:
        bug_report.status = bug_report_data.status.value
    
    # Update severity if provided
    if bug_report_data.severity:
        bug_report.severity = bug_report_data.severity.value
    
    await db.commit()
    await db.refresh(bug_report)
    
    return bug_report


@router.delete("/{bug_report_id}")
async def delete_bug_report(
    bug_report_id: int,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """
    Delete a bug report.
    Users can delete their own reports, admins can delete any report.
    """
    current_user = user_permissions.get("user")
    if not current_user:
        raise HTTPException(status_code=401, detail="User not authenticated")
    
    # Get bug report
    result = await db.execute(select(BugReport).where(BugReport.id == bug_report_id))
    bug_report = result.scalar_one_or_none()
    
    if not bug_report:
        raise HTTPException(status_code=404, detail="Bug report not found")
    
    # Check access permissions
    if current_user.type_.value != UserTypeEnum.admin.value:
        # Regular users can only delete their own reports
        if bug_report.user_id != current_user.id:
            raise HTTPException(status_code=403, detail="Access denied. You can only delete your own bug reports")
    
    await db.delete(bug_report)
    await db.commit()
    
    return {"message": "Bug report deleted successfully"}

