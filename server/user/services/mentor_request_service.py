from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy import select, and_, or_
from typing import List, Optional, Union
from uuid import UUID

from server.user.enums.user_enums import MentorRequestStatusEnum
from server.user.models.user import MentorRequest, StudentMentor
from server.user.schemas.mentor_request_schema import MentorRequestCreate, MentorRequestUpdate


class MentorRequestService:
    @staticmethod
    async def get_multi(
        db: AsyncSession,
        current_user_id: Optional[int] = None,
        student_id: Optional[int] = None,
        mentor_id: Optional[int] = None,
        status: Optional[str] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[MentorRequest]:
        """Get multiple mentor requests with filters"""
        query = select(MentorRequest).options(
            selectinload(MentorRequest.student),
            selectinload(MentorRequest.mentor)
        )
        
        # Apply filters
        conditions = []
        
        if current_user_id is not None:
            # Show requests where user is student or mentor, or unassigned requests (mentor_id is null)
            conditions.append(
                or_(
                    MentorRequest.student_id == current_user_id,
                    MentorRequest.mentor_id == current_user_id,
                    MentorRequest.mentor_id.is_(None)
                )
            )
        
        if student_id:
            conditions.append(MentorRequest.student_id == student_id)
        
        if mentor_id:
            conditions.append(MentorRequest.mentor_id == mentor_id)
        
        if status:
            conditions.append(MentorRequest.status == status)
        
        if conditions:
            query = query.where(and_(*conditions))
        
        query = query.offset(skip).limit(limit)
        result = await db.execute(query)
        return result.scalars().all()

    @staticmethod
    async def get_unassigned(
        db: AsyncSession,
        status: Optional[str] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[MentorRequest]:
        """Get unassigned mentor requests (where mentor_id is null)"""
        query = select(MentorRequest).options(
            selectinload(MentorRequest.student),
            selectinload(MentorRequest.mentor)
        ).where(MentorRequest.mentor_id.is_(None))
        
        if status:
            query = query.where(MentorRequest.status == status)
        
        query = query.offset(skip).limit(limit)
        result = await db.execute(query)
        return result.scalars().all()

    @staticmethod
    async def get(
        db: AsyncSession,
        current_user_id: Optional[int] = None,
        request_id: Union[int, UUID] = None
    ) -> Optional[MentorRequest]:
        """Get a specific mentor request"""
        query = select(MentorRequest).options(
            selectinload(MentorRequest.student),
            selectinload(MentorRequest.mentor)
        )
        
        if isinstance(request_id, UUID):
            query = query.where(MentorRequest.uid == request_id)
        else:
            query = query.where(MentorRequest.id == request_id)
        
        if current_user_id:
            # Only show if user is student or mentor
            query = query.where(
                or_(
                    MentorRequest.student_id == current_user_id,
                    MentorRequest.mentor_id == current_user_id,
                    MentorRequest.mentor_id.is_(None)
                )
            )
        
        result = await db.execute(query)
        return result.scalar_one_or_none()

    @staticmethod
    async def create(db: AsyncSession, obj_in: MentorRequestCreate) -> MentorRequest:
        """Create a new mentor request"""
        from server.user.models.user import User
        from sqlalchemy import and_
        
        data = obj_in.model_dump()
        
        # Validate that mentor exists
        if data.get("mentor_id"):
            mentor_result = await db.execute(select(User).where(User.id == data["mentor_id"]))
            mentor = mentor_result.scalar_one_or_none()
            if not mentor:
                raise ValueError(f"Mentor with ID {data['mentor_id']} does not exist")
        
        # Validate that student exists
        if data.get("student_id"):
            student_result = await db.execute(select(User).where(User.id == data["student_id"]))
            student = student_result.scalar_one_or_none()
            if not student:
                raise ValueError(f"Student with ID {data['student_id']} does not exist")
            
            # Check if student already has a pending mentor request
            existing_request = await db.execute(
                select(MentorRequest).where(
                    and_(
                        MentorRequest.student_id == data["student_id"],
                        MentorRequest.status == MentorRequestStatusEnum.pending
                    )
                )
            )
            if existing_request.scalar_one_or_none():
                raise ValueError("Student already has a pending mentor request")
        
        db_obj = MentorRequest(**data)
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    @staticmethod
    async def update(
        db: AsyncSession,
        db_obj: MentorRequest,
        obj_in: MentorRequestUpdate
    ) -> MentorRequest:
        """Update a mentor request"""
        for field, value in obj_in.model_dump(exclude_unset=True).items():
            setattr(db_obj, field, value)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    @staticmethod
    async def remove(db: AsyncSession, request_id: Union[int, UUID]) -> Optional[MentorRequest]:
        """Remove a mentor request"""
        query = select(MentorRequest)
        if isinstance(request_id, UUID):
            query = query.where(MentorRequest.uid == request_id)
        else:
            query = query.where(MentorRequest.id == request_id)
        
        result = await db.execute(query)
        obj = result.scalar_one_or_none()
        if obj:
            await db.delete(obj)
            await db.commit()
        return obj

    @staticmethod
    async def accept_request(db: AsyncSession, request_id: Union[int, UUID], current_user_id: int) -> MentorRequest:
        """Accept a mentor request and create student-mentor relationship"""
        request = await MentorRequestService.get(db, request_id=request_id)
        if not request:
            raise ValueError("Mentor request not found")
        
        if request.status.value != MentorRequestStatusEnum.pending.value:
            print(f"request status is {request.status.value}")
            raise ValueError(f"Request is not {MentorRequestStatusEnum.pending.value}")
        
        mentor_id = request.mentor_id
        if request.mentor_id is None:
            mentor_id = current_user_id

        # Update request status and mentor_id in request
        request.status = MentorRequestStatusEnum.accepted.value
        request.mentor_id = mentor_id
        await db.commit()
        await db.refresh(request)

        # Create student-mentor relationship
        relationship = StudentMentor(
            student_id=request.student_id,
            mentor_id=mentor_id,
            is_active=True
        )
        db.add(relationship)
        await db.commit()
        
        # Send email notification to student via EmailService
        try:
            from server.core.email.email_service import EmailService
            email_service = EmailService()
            await email_service.send_mentor_request_accepted(request.student, request.mentor)
        except Exception as e:
            # Log error but don't fail the request acceptance
            import logging
            logging.error(f"Failed to send mentor request accepted email: {e}")

        return request

    @staticmethod
    async def reject_request(db: AsyncSession, request_id: Union[int, UUID]) -> MentorRequest:
        """Reject a mentor request"""
        request = await MentorRequestService.get(db, request_id=request_id)
        if not request:
            raise ValueError("Mentor request not found")
        
        if request.status.value != MentorRequestStatusEnum.pending.value:
            print(f"request status is {request.status.value=} {MentorRequestStatusEnum.pending.value=}")
            raise ValueError(f"Request is not {MentorRequestStatusEnum.pending}")
        
        request.status = MentorRequestStatusEnum.rejected
        await db.commit()
        await db.refresh(request)
        
        return request

    @staticmethod
    async def get_my_requests(db: AsyncSession, user_id: int) -> List[MentorRequest]:
        """Get mentor requests created by a specific user"""
        result = await db.execute(
            select(MentorRequest)
            .options(selectinload(MentorRequest.mentor))
            .where(MentorRequest.student_id == user_id)
        )
        return result.scalars().all()

    @staticmethod
    async def get_my_pending_requests(db: AsyncSession, user_id: int) -> List[MentorRequest]:
        """Get pending mentor requests for a specific mentor"""
        result = await db.execute(
            select(MentorRequest)
            .options(selectinload(MentorRequest.student))
            .where(
                and_(
                    MentorRequest.mentor_id == user_id,
                    MentorRequest.status == MentorRequestStatusEnum.pending.value
                )
            )
        )
        return result.scalars().all()
