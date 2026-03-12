import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Sequence, Union
from server.book.schemas.question_schema import QuestionCreate, QuestionUpdate, QuestionRead
from server.book.services.question_service import QuestionService
from server.core.postgres.setup_db import get_session
from server.user.services import jwt_auth
from server.user.decorators.student_required_decorator import student_required
from server.book.enums.sort_enums import SortOrderEnum
from server.book.enums.book_enums import QuestionStatusEnum
from server.user.models.user import StudentMentor
from server.user.services.student_mentor_service import StudentMentorService
from fastapi_pagination import Page, add_pagination, paginate
from fastapi_pagination.utils import disable_installed_extensions_check
from uuid import UUID

disable_installed_extensions_check()

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/", response_model=Page[QuestionRead])
async def read_questions(
    verse_id: int = None,
    chapter_id: int = None,
    student_id: int = None, 
    mentor_id: int = None,
    status: str = None,
    is_archived: bool = None,
    is_active_student_mentor: bool = None,
    has_unread_messages: bool = None,
    ids: str = Query(None, description="Filter questions by comma-separated list of IDs (e.g., '1,2,3,4')"),
    sort_order: SortOrderEnum = SortOrderEnum.DESC,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    # Parse ids string to list of integers
    ids_list = None
    if ids:
        try:
            ids_list = [int(id_str.strip()) for id_str in ids.split(',') if id_str.strip()]
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid IDs format. Use comma-separated integers (e.g., '1,2,3,4')")
    
    # Extract user info from JWT token
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None

    # Show public questions and questions where user is student or mentor
    # Include unread messages count for each question
    questions = await QuestionService.get_questions_with_unread_counts(
        db,
        current_user_id=current_user_id,
        verse_id=verse_id,
        chapter_id=chapter_id,
        student_id=student_id,
        mentor_id=mentor_id,
        status=status,
        is_archived=is_archived,
        is_active_student_mentor=is_active_student_mentor,
        has_unread_messages=has_unread_messages,
        ids=ids_list,
        sort_order=sort_order.value
    )
    
    return paginate(questions)


@router.get("/{question_id}", response_model=QuestionRead)
async def read_question(
    question_id: Union[int, UUID],
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None

    question = await QuestionService.get(db, current_user_id=current_user_id, question_id=question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    
    # Users can only access public questions or questions they're involved in
    if (question.student_id == current_user_id or 
        question.mentor_id == current_user_id):
        # Calculate unread messages count for this question
        unread_count = await QuestionService.calculate_unread_messages_count(
            db, question.id, current_user_id
        )
        question._unread_messages_count = unread_count
        return question
    
    raise HTTPException(status_code=403, detail="Access denied")

@router.post("/", response_model=QuestionRead)
@student_required()
async def create_question(
    question_in: QuestionCreate, 
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    # Set the current user as the student who asked the question
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None
    question_data = question_in.model_dump()
    question_data["student_id"] = current_user_id
    if not question_data.get("mentor_id"):
        raise HTTPException(status_code=400, detail="You must set mentor_id when creating a question")

    # Check if the student has an active relationship with the specified mentor
    result = await db.execute(
        select(StudentMentor)
        .where(StudentMentor.student_id == current_user_id)
        .where(StudentMentor.mentor_id == question_data.get("mentor_id"))
        .where(StudentMentor.is_active == True)
    )
    relationship = result.scalar_one_or_none()
    
    if not relationship:
        raise HTTPException(status_code=400, detail="You cannot ask a question to a mentor you are not assigned to")
    
    # Create question
    question = await QuestionService.create(db, QuestionCreate(**question_data))
    
    # Create notification for mentor when student creates a question
    if question.mentor_id:
        try:
            from server.user.services.notification_service import NotificationService
            from server.user.schemas.notification_schema import NotificationCreate
            from server.user.mixins.user import UserCRUD
            
            # Get student info for the notification message
            student = await UserCRUD.get_first_by_filter(
                filters={"id": current_user_id},
                session=db
            )
            student_name = f"{student.first_name} {student.last_name}" if student else "A student"
            
            notification_data = NotificationCreate(
                title="New Question asked",
                message=question.title,
                is_read=False,
                is_active=True,
                question_id=question.id
            )
            
            await NotificationService.create(
                db=db,
                obj_in=notification_data,
                user_id=question.mentor_id
            )
            logger.info(f"Created notification for question {question.id} to mentor {question.mentor_id}")
        except Exception as e:
            # Log error but don't fail the question creation
            logger.error(f"Failed to create notification for question {question.id}: {e}", exc_info=True)
    
    # Add user activity for creating question
    from server.user.services.user_activity_service import UserActivityService
    await UserActivityService.add_activity(
        db=db,
        user_id=current_user_id,
        is_active=True
    )
    
    return question

@router.put("/{question_id}", response_model=QuestionRead)
async def update_question(
    question_id: Union[int, UUID],
    question_in: QuestionUpdate,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None

    question = await QuestionService.get(db, current_user_id=current_user_id, question_id=question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    
    # Check if user can update the question
    can_update = False
    
    # Student can update their own question
    if question.student_id == current_user_id:
        can_update = True
    
    # Mentor can update questions from their students
    elif question.mentor_id == current_user_id and question.student_id:
        relationship = await StudentMentorService.get_active_mentor_relationship(
            db, current_user_id, question.student_id
        )
        if relationship:
            can_update = True
    
    if not can_update:
        raise HTTPException(status_code=403, detail="Only the student who asked the question or their assigned mentor can update it")
    
    # Validate status field if provided
    if question_in.status is not None:
        valid_statuses = [QuestionStatusEnum.in_discussion.value, QuestionStatusEnum.done.value]
        if question_in.status not in valid_statuses:
            raise HTTPException(
                status_code=422, 
                detail=f"Invalid status value. Status must be one of: {', '.join(valid_statuses)}"
            )
    
    return await QuestionService.update(db, question, question_in)

@router.delete("/{question_id}", response_model=QuestionRead)
async def delete_question(
    question_id: Union[int, UUID], 
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None

    question = await QuestionService.get(db, current_user_id=current_user_id, question_id=question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    
    # Only the student who asked the question can delete it
    if question.student_id != current_user_id:
        raise HTTPException(status_code=403, detail="Only the student who asked the question can delete it")
    
    return await QuestionService.remove(db, question_id)

add_pagination(router)

