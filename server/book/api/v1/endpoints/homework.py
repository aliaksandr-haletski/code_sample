from calendar import c
import logging
from typing import List, Optional, Union
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi_pagination import Page, add_pagination, paginate
from fastapi_pagination.utils import disable_installed_extensions_check

from server.core.postgres.setup_db import get_session
from server.book.services.homework_service import HomeworkService
from server.book.schemas.homework_schema import (
    HomeworkCreate, 
    HomeworkUpdate, 
    HomeworkRead,
    HomeworkWithFiles
)
from server.book.enums.book_enums import HomeworkStatusEnum
from server.user.services.jwt_auth_service import jwt_auth
from server.user.enums.user_enums import UserTypeEnum

logger = logging.getLogger()

router = APIRouter()


@router.post("/", response_model=HomeworkRead)
async def create_homework(
    homework_data: HomeworkCreate,
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """
    Create a new homework assignment (admin or mentor only)
    """
    try:
        current_user = user_permissions.get("user")
        
        # Check if user is admin or mentor
        if current_user.type_ not in [UserTypeEnum.admin, UserTypeEnum.mentor]:
            raise HTTPException(status_code=403, detail="Admin or mentor privileges required")
        
        homework_service = HomeworkService()
        
        # If mentor is creating homework, set them as the mentor_id
        if current_user.type_ == UserTypeEnum.mentor:
            homework_data_dict = homework_data.model_dump()
            homework_data_dict['mentor_id'] = current_user.id
            homework = await homework_service.create(session, HomeworkCreate(**homework_data_dict))
        else:
            homework = await homework_service.create(session, homework_data)
        
        # Create notification for student when homework is created
        if homework.student_id:
            try:
                from server.user.services.notification_service import NotificationService
                from server.user.schemas.notification_schema import NotificationCreate
                
                notification_data = NotificationCreate(
                    title="New Homework assigned",
                    message=homework.title,
                    is_read=False,
                    is_active=True,
                    homework_id=homework.id
                )
                
                await NotificationService.create(
                    db=session,
                    obj_in=notification_data,
                    user_id=homework.student_id
                )
                logger.info(f"Created notification for homework {homework.id} to student {homework.student_id}")
            except Exception as e:
                # Log error but don't fail the homework creation
                logger.error(f"Failed to create notification for homework {homework.id}: {e}", exc_info=True)
        
        return homework
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create homework: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to create homework")


@router.get("/", response_model=Page[HomeworkRead])
async def get_homeworks(
    student_id: Optional[int] = Query(None, description="Filter by student ID"),
    mentor_id: Optional[int] = Query(None, description="Filter by mentor ID"),
    book_id: Optional[int] = Query(None, description="Filter by book ID"),
    status: Optional[str] = Query(None, description="Filter by status (single status or comma-separated list of statuses)"),
    is_archived: Optional[bool] = Query(None, description="Filter by archive status"),
    has_unread_messages: Optional[bool] = Query(None, description="Filter by unread messages"),
    ids: str = Query(None, description="Filter homeworks by comma-separated list of IDs (e.g., '1,2,3,4')"),
    sort_by: str = Query("created_at", description="Sort by field (created_at, updated_on, due_date, title)"),
    sort_order: str = Query("desc", description="Sort order (asc, desc)"),
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """
    Get list of homework assignments with filters and sorting
    """
    try:
        current_user = user_permissions.get("user")
        
        homework_service = HomeworkService()
        
        # Parse ids string to list of integers
        ids_list = None
        if ids:
            try:
                ids_list = [int(id_str.strip()) for id_str in ids.split(',') if id_str.strip()]
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid IDs format. Use comma-separated integers (e.g., '1,2,3,4')")
        
        # Process status parameter - convert comma-separated string to list if needed
        processed_status = None
        if status:
            if ',' in status:
                # Split comma-separated statuses and convert to enum values
                status_strings = [s.strip() for s in status.split(',')]
                try:
                    processed_status = [HomeworkStatusEnum(s) for s in status_strings]
                except ValueError as e:
                    raise HTTPException(status_code=400, detail=f"Invalid status value: {e}")
            else:
                # Single status, convert to enum
                try:
                    processed_status = HomeworkStatusEnum(status)
                except ValueError as e:
                    raise HTTPException(status_code=400, detail=f"Invalid status value: {e}")
        
        # If user is not admin, they can only see their own homework
        if current_user.type_ != UserTypeEnum.admin:
            if current_user.type_ == UserTypeEnum.mentor:
                # Mentors can see homework where they are assigned as mentor
                # Also check if mentor is also a student - they should see homework where they are student
                # Get homework where user is mentor
                mentor_homework_tuples = await homework_service.get_homeworks_with_unread_counts(
                    db=session,
                    current_user_id=current_user.id,
                    mentor_id=current_user.id,
                    student_id=student_id,
                    book_id=book_id,
                    status=processed_status,
                    is_archived=is_archived,
                    has_unread_messages=has_unread_messages,
                    ids=ids_list,
                    sort_by=sort_by,
                    sort_order=sort_order
                )
                if student_id == current_user.id:
                    # Get homework where user is student
                    student_homework_tuples = await homework_service.get_homeworks_with_unread_counts(
                        db=session,
                        current_user_id=current_user.id,
                        student_id=current_user.id,
                        mentor_id=mentor_id,
                        book_id=book_id,
                        status=processed_status,
                        is_archived=is_archived,
                        has_unread_messages=has_unread_messages,
                        ids=ids_list,
                        sort_by=sort_by,
                        sort_order=sort_order
                    )
                    # Combine both lists and remove duplicates
                    all_homework_tuples = mentor_homework_tuples + student_homework_tuples
                else:
                    all_homework_tuples = mentor_homework_tuples

                # Remove duplicates based on homework ID
                seen_ids = set()
                homework_tuples = []
                for hw_tuple in all_homework_tuples:
                    hw_id = hw_tuple[0].id
                    if hw_id not in seen_ids:
                        seen_ids.add(hw_id)
                        homework_tuples.append(hw_tuple)
            else:
                # Regular students see only their homework
                homework_tuples = await homework_service.get_homeworks_with_unread_counts(
                    db=session,
                    current_user_id=current_user.id,
                    student_id=current_user.id,
                    mentor_id=mentor_id,
                    book_id=book_id,
                    status=processed_status,
                    is_archived=is_archived,
                    has_unread_messages=has_unread_messages,
                    ids=ids_list,
                    sort_by=sort_by,
                    sort_order=sort_order
                )
        else:
            # Admin can see all homework with any filters
            homework_tuples = await homework_service.get_homeworks_with_unread_counts(
                db=session,
                current_user_id=current_user.id,
                student_id=student_id,
                mentor_id=mentor_id,
                book_id=book_id,
                status=processed_status,
                is_archived=is_archived,
                has_unread_messages=has_unread_messages,
                ids=ids_list,
                sort_by=sort_by,
                sort_order=sort_order
            )
        
        # Convert tuples to HomeworkRead objects with unread_messages
        homeworks = []
        for homework, unread_count in homework_tuples:
            homework_dict = {
                "id": homework.id,
                "uid": homework.uid,
                "title": homework.title,
                "description": homework.description,
                "due_date": homework.due_date,
                "book_id": homework.book_id,
                "student_id": homework.student_id,
                "mentor_id": homework.mentor_id,
                "status": homework.status,
                "completed_at": homework.completed_at,
                "is_archived": homework.is_archived,
                "created_at": homework.created_at,
                "updated_on": homework.updated_on,
                "unread_messages": unread_count
            }
            homework_read = HomeworkRead(**homework_dict)
            homeworks.append(homework_read)
        
        return paginate(homeworks)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get homeworks: {e}")
        raise HTTPException(status_code=500, detail="Failed to get homeworks")


@router.get("/{homework_id}", response_model=HomeworkWithFiles)
async def get_homework(
    homework_id: int,
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """
    Get a specific homework assignment with files
    """
    try:
        current_user = user_permissions.get("user")
        
        homework_service = HomeworkService()
        homework = await homework_service.get(session, homework_id)
        
        if not homework:
            raise HTTPException(status_code=404, detail="Homework not found")
        
        # Check permissions
        if current_user.type_ != UserTypeEnum.admin:
            if current_user.type_ == UserTypeEnum.mentor:
                # Mentor can access if they are the mentor OR if they are the student
                if homework.mentor_id != current_user.id and homework.student_id != current_user.id:
                    raise HTTPException(status_code=403, detail="Access denied")
            else:
                if homework.student_id != current_user.id:
                    raise HTTPException(status_code=403, detail="Access denied")
        
        # Calculate unread messages count for this homework
        unread_count = await homework_service.calculate_unread_messages_count(
            session, homework.id, current_user.id
        )
        
        # Create response with unread count
        homework_dict = {
            "id": homework.id,
            "uid": homework.uid,
            "title": homework.title,
            "description": homework.description,
            "due_date": homework.due_date,
            "book_id": homework.book_id,
            "student_id": homework.student_id,
            "mentor_id": homework.mentor_id,
            "status": homework.status,
            "completed_at": homework.completed_at,
            "is_archived": homework.is_archived,
            "created_at": homework.created_at,
            "updated_on": homework.updated_on,
            "unread_messages": unread_count
        }
        
        return HomeworkRead(**homework_dict)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get homework {homework_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to get homework")


@router.patch("/{homework_id}", response_model=HomeworkRead)
async def update_homework(
    homework_id: int,
    homework_data: HomeworkUpdate,
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """
    Update a homework assignment (admin or mentor only)
    """
    try:
        current_user = user_permissions.get("user")
        
        # Check if user is admin or mentor
        if current_user.type_ not in [UserTypeEnum.admin, UserTypeEnum.mentor]:
            raise HTTPException(status_code=403, detail="Admin or mentor privileges required")
        
        homework_service = HomeworkService()
        
        # Get existing homework
        homework = await homework_service.get(session, homework_id)
        if not homework:
            raise HTTPException(status_code=404, detail="Homework not found")
        
        # Update homework
        updated_homework = await homework_service.update(session, homework, homework_data)
        return updated_homework
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update homework {homework_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to update homework")


@router.delete("/{homework_id}")
async def delete_homework(
    homework_id: int,
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """
    Delete a homework assignment (admin or mentor only)
    """
    try:
        current_user = user_permissions.get("user")
        
        # Check if user is admin or mentor
        if current_user.type_ not in [UserTypeEnum.admin, UserTypeEnum.mentor]:
            raise HTTPException(status_code=403, detail="Admin or mentor privileges required")
        
        homework_service = HomeworkService()
        
        # Get existing homework
        homework = await homework_service.get(session, homework_id)
        if not homework:
            raise HTTPException(status_code=404, detail="Homework not found")
        
        # Get file count before deletion
        file_count = len(homework.files) if homework.files else 0
        
        # Delete homework
        deleted_homework = await homework_service.remove(session, homework_id)
        
        return {
            "message": "Homework deleted successfully",
            "deleted_files_count": file_count,
            "homework_title": homework.title
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete homework {homework_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete homework")


@router.patch("/{homework_id}/status", response_model=HomeworkRead)
async def update_homework_status(
    homework_id: int,
    status_data: dict,
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """
    Update homework status with business rule validation
    
    Permissions:
    - Admins can update any homework status with all transitions
    - Mentors can update homework they assigned with all transitions
    - Students can only mark their homework as submitted (assigned -> submitted, in_progress -> submitted)
    
    Allowed transitions by role:
    - Admins/Mentors: All transitions (assigned -> submitted -> in_progress/completed -> submitted/completed)
    - Students: Only assigned -> submitted and in_progress -> submitted
    """
    try:
        # Extract status from request body
        status_value = status_data.get("status")
        if not status_value:
            raise HTTPException(status_code=400, detail="Status field is required in request body")
        
        try:
            status = HomeworkStatusEnum(status_value)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid status value: {status_value}. Valid values: {[s.value for s in HomeworkStatusEnum]}")
        
        logger.info(f"update_homework_status called with homework_id={homework_id}, status={status}")
        current_user = user_permissions.get("user")
        
        homework_service = HomeworkService()
        
        # Get existing homework
        homework = await homework_service.get(session, homework_id)
        if not homework:
            raise HTTPException(status_code=404, detail="Homework not found")
        
        # Debug: log homework details
        logger.info(f"Homework {homework_id}: mentor_id={homework.mentor_id}, student_id={homework.student_id}")
        logger.info(f"Current user: {current_user.id}, type: {current_user.type_}")
        
        # Check permissions
        if current_user.type_ != UserTypeEnum.admin:
            if current_user.type_ == UserTypeEnum.mentor:
                # Mentor can update if they are the mentor OR if they are the student
                if homework.mentor_id != current_user.id and homework.student_id != current_user.id:
                    raise HTTPException(status_code=403, detail="Access denied")
            else:
                if homework.student_id != current_user.id:
                    raise HTTPException(status_code=403, detail="Access denied")
        
        # Update status with validation
        update_data = HomeworkUpdate(status=status)
        updated_homework = await homework_service.update(session, homework, update_data, current_user.type_)
        
        return updated_homework
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update homework status {homework_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to update homework status")


@router.get("/my/", response_model=Page[HomeworkRead])
async def get_my_homeworks(
    status: Optional[str] = Query(None, description="Filter by status (single status or comma-separated list of statuses)"),
    is_archived: Optional[bool] = Query(None, description="Filter by archive status"),
    has_unread_messages: Optional[bool] = Query(None, description="Filter by unread messages"),
    sort_by: str = Query("created_at", description="Sort by field (created_at, updated_on, due_date, title)"),
    sort_order: str = Query("desc", description="Sort order (asc, desc)"),
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """
    Get current user's homework assignments
    
    For mentors: Returns homework they assigned (as mentor) AND homework assigned to them (as student)
    For students: Returns homework assigned to them
    """
    try:
        current_user = user_permissions.get("user")
        
        # Process status parameter - convert comma-separated string to list if needed
        processed_status = None
        if status:
            if ',' in status:
                # Split comma-separated statuses and convert to enum values
                status_strings = [s.strip() for s in status.split(',')]
                try:
                    processed_status = [HomeworkStatusEnum(s) for s in status_strings]
                except ValueError as e:
                    raise HTTPException(status_code=400, detail=f"Invalid status value: {e}")
            else:
                # Single status, convert to enum
                try:
                    processed_status = HomeworkStatusEnum(status)
                except ValueError as e:
                    raise HTTPException(status_code=400, detail=f"Invalid status value: {e}")
        
        homework_service = HomeworkService()
        
        if current_user.type_ == UserTypeEnum.mentor:
            # Mentor sees homework they assigned AND homework assigned to them
            # Get homework where user is mentor
            mentor_homework_tuples = await homework_service.get_homeworks_with_unread_counts(
                db=session,
                current_user_id=current_user.id,
                mentor_id=current_user.id,
                status=processed_status,
                is_archived=is_archived,
                has_unread_messages=has_unread_messages,
                sort_by=sort_by,
                sort_order=sort_order
            )
            # Get homework where user is student
            student_homework_tuples = await homework_service.get_homeworks_with_unread_counts(
                db=session,
                current_user_id=current_user.id,
                student_id=current_user.id,
                status=processed_status,
                is_archived=is_archived,
                has_unread_messages=has_unread_messages,
                sort_by=sort_by,
                sort_order=sort_order
            )
            # Combine both lists
            homework_tuples = mentor_homework_tuples + student_homework_tuples
        else:
            # Student sees homework assigned to them
            homework_tuples = await homework_service.get_homeworks_with_unread_counts(
                db=session,
                current_user_id=current_user.id,
                student_id=current_user.id,
                status=processed_status,
                is_archived=is_archived,
                has_unread_messages=has_unread_messages,
                sort_by=sort_by,
                sort_order=sort_order
            )
        
        # Convert tuples to HomeworkRead objects with unread_messages
        homeworks = []
        for homework, unread_count in homework_tuples:
            homework_dict = {
                "id": homework.id,
                "uid": homework.uid,
                "title": homework.title,
                "description": homework.description,
                "due_date": homework.due_date,
                "book_id": homework.book_id,
                "student_id": homework.student_id,
                "mentor_id": homework.mentor_id,
                "status": homework.status,
                "completed_at": homework.completed_at,
                "is_archived": homework.is_archived,
                "created_at": homework.created_at,
                "updated_on": homework.updated_on,
                "unread_messages": unread_count
            }
            homework_read = HomeworkRead(**homework_dict)
            homeworks.append(homework_read)
        
        return paginate(homeworks)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get user homeworks: {e}")
        raise HTTPException(status_code=500, detail="Failed to get user homeworks")


add_pagination(router)
