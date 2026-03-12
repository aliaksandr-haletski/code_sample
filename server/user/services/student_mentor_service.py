import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy import select, and_, or_
from typing import List, Optional, Union, TYPE_CHECKING
from uuid import UUID

from server.user.models.user import StudentMentor
from server.user.schemas.student_mentor_schema import StudentMentorCreate, StudentMentorUpdate

if TYPE_CHECKING:
    from server.user.models.user import User

logger = logging.getLogger(__name__)

class StudentMentorService:
    @staticmethod
    async def get_multi(
        db: AsyncSession,
        current_user_id: Optional[int] = None,
        student_id: Optional[int] = None,
        mentor_id: Optional[int] = None,
        is_active: Optional[bool] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[StudentMentor]:
        """Get multiple student-mentor relationships with filters"""
        query = select(StudentMentor).options(
            selectinload(StudentMentor.student),
            selectinload(StudentMentor.mentor)
        )
        
        # Apply filters
        conditions = []
        
        if current_user_id:
            # Show relationships where user is student or mentor
            conditions.append(
                or_(
                    StudentMentor.student_id == current_user_id,
                    StudentMentor.mentor_id == current_user_id
                )
            )
        
        if student_id:
            conditions.append(StudentMentor.student_id == student_id)
        
        if mentor_id:
            conditions.append(StudentMentor.mentor_id == mentor_id)
        
        if is_active is not None:
            conditions.append(StudentMentor.is_active == is_active)
        
        if conditions:
            query = query.where(and_(*conditions))
        
        query = query.offset(skip).limit(limit)
        result = await db.execute(query)
        return result.scalars().all()

    @staticmethod
    async def get(
        db: AsyncSession,
        current_user_id: Optional[int] = None,
        relationship_id: int = None
    ) -> Optional[StudentMentor]:
        """Get a specific student-mentor relationship"""
        query = select(StudentMentor).options(
            selectinload(StudentMentor.student),
            selectinload(StudentMentor.mentor)
        ).where(StudentMentor.id == relationship_id)
        
        if current_user_id:
            # Only show if user is student or mentor
            query = query.where(
                or_(
                    StudentMentor.student_id == current_user_id,
                    StudentMentor.mentor_id == current_user_id
                )
            )
        
        result = await db.execute(query)
        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_id(
        db: AsyncSession,
        relationship_id: int
    ) -> Optional[StudentMentor]:
        """Get a specific student-mentor relationship by ID without access restrictions"""
        query = select(StudentMentor).options(
            selectinload(StudentMentor.student),
            selectinload(StudentMentor.mentor)
        ).where(StudentMentor.id == relationship_id)
        
        result = await db.execute(query)
        return result.scalar_one_or_none()

    @staticmethod
    async def create(db: AsyncSession, obj_in: StudentMentorCreate) -> StudentMentor:
        """Create a new student-mentor relationship"""
        data = obj_in.model_dump()
        db_obj = StudentMentor(**data)
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    @staticmethod
    async def update(
        db: AsyncSession,
        db_obj: StudentMentor,
        obj_in: StudentMentorUpdate
    ) -> StudentMentor:
        """Update a student-mentor relationship"""
        for field, value in obj_in.model_dump(exclude_unset=True).items():
            setattr(db_obj, field, value)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    @staticmethod
    async def remove(db: AsyncSession, relationship_id: int) -> Optional[StudentMentor]:
        """Remove a student-mentor relationship"""
        result = await db.execute(
            select(StudentMentor).where(StudentMentor.id == relationship_id)
        )
        obj = result.scalar_one_or_none()
        if obj:
            await db.delete(obj)
            await db.commit()
        return obj

    @staticmethod
    async def get_my_mentors(db: AsyncSession, user_id: int) -> List[StudentMentor]:
        """Get mentors for a specific user"""
        result = await db.execute(
            select(StudentMentor)
            .options(selectinload(StudentMentor.mentor))
            .where(
                and_(
                    StudentMentor.student_id == user_id,
                    StudentMentor.is_active == True
                )
            )
        )
        return result.scalars().all()

    @staticmethod
    async def get_my_students(db: AsyncSession, user_id: int) -> List[StudentMentor]:
        """Get students for a specific mentor"""
        result = await db.execute(
            select(StudentMentor)
            .options(selectinload(StudentMentor.student))
            .where(
                and_(
                    StudentMentor.mentor_id == user_id,
                    StudentMentor.is_active == True
                )
            )
        )
        return result.scalars().all()

    @staticmethod
    async def get_active_mentor_relationship(
        db: AsyncSession,
        mentor_id: int,
        student_id: int
    ) -> Optional[StudentMentor]:
        """Get active mentor-student relationship"""
        result = await db.execute(
            select(StudentMentor).where(
                and_(
                    StudentMentor.mentor_id == mentor_id,
                    StudentMentor.student_id == student_id,
                    StudentMentor.is_active == True
                )
            )
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def remove_student_from_mentor(
        db: AsyncSession, 
        relationship: StudentMentor, 
        mentor: 'User'
    ) -> StudentMentor:
        """Remove a student from mentor's list (set inactive, archive related content, delete mentor request, and send email notification)"""
        from server.user.models.user import MentorRequest
        from server.user.enums.user_enums import MentorRequestStatusEnum
        from server.core.email.email_service import EmailService
        from server.book.models.book import Question
        from server.book.models.homework import Homework
        
        # Set relationship to inactive
        relationship.is_active = False
        
        # Get student details for email
        student = relationship.student
        
        # Delete the mentor request that was accepted by this mentor for this student
        try:
            mentor_request_result = await db.execute(
                select(MentorRequest).where(
                    and_(
                        MentorRequest.student_id == student.id,
                        MentorRequest.mentor_id == mentor.id,
                        MentorRequest.status == MentorRequestStatusEnum.accepted.value
                    )
                )
            )
            mentor_request = mentor_request_result.scalar_one_or_none()
            
            if mentor_request:
                await db.delete(mentor_request)
                logger.info(f"Deleted mentor request {mentor_request.id} for student {student.id} and mentor {mentor.id}")
                
        except Exception as e:
            # Log error but don't fail the operation

            logger.error(f"Failed to delete mentor request for student {student.id} and mentor {mentor.id}: {e}")
        
        # Archive all questions related to this student-mentor relationship
        try:
            questions_result = await db.execute(
                select(Question).where(
                    and_(
                        Question.student_id == student.id,
                        Question.mentor_id == mentor.id
                    )
                )
            )
            questions = questions_result.scalars().all()
            
            for question in questions:
                question.is_archived = True
            
            # Archive all homeworks related to this student-mentor relationship
            homeworks_result = await db.execute(
                select(Homework).where(
                    and_(
                        Homework.student_id == student.id,
                        Homework.mentor_id == mentor.id
                    )
                )
            )
            homeworks = homeworks_result.scalars().all()
            
            for homework in homeworks:
                homework.is_archived = True
                
        except Exception as e:
            # Log error but don't fail the operation
            logger.error(f"Failed to archive questions/homeworks for student {student.id} and mentor {mentor.id}: {e}")
        
        await db.commit()
        await db.refresh(relationship)
        
        # Send email notification to student
        try:
            email_service = EmailService()
            await email_service.send_mentor_unavailable(student, mentor)
        except Exception as e:
            # Log error but don't fail the operation
            logger.error(f"Failed to send mentor unavailable email to {student.email}: {e}")
        
        return relationship
