import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy import select, and_, or_, desc, asc
from typing import List, Optional, Union
from uuid import UUID

from server.user.enums.user_enums import MentoringRequestStatusEnum
from server.user.models.user import MentoringRequest
from server.user.schemas.mentoring_request_schema import MentoringRequestCreate, MentoringRequestUpdate

logger = logging.getLogger()


class MentoringRequestService:
    @staticmethod
    async def get_multi(
        db: AsyncSession,
        current_user_id: Optional[int] = None,
        user_id: Optional[int] = None,
        status: Optional[str] = None,
        skip: int = 0,
        limit: int = 100,
        is_admin: bool = False,
        sort_by: str = "created_at",
        sort_order: str = "desc"
    ) -> List[MentoringRequest]:
        """Get multiple mentoring requests with filters and sorting"""
        query = select(MentoringRequest).options(
            selectinload(MentoringRequest.user)
        )
        
        # Apply filters
        conditions = []
        
        if not is_admin:
            # Non-admin users can only see their own requests
            if current_user_id:
                conditions.append(MentoringRequest.user_id == current_user_id)
            else:
                # If no current_user_id provided for non-admin, return empty list
                return []
        else:
            # Admin can filter by specific user if provided
            if user_id:
                conditions.append(MentoringRequest.user_id == user_id)
        
        if status:
            # Convert string status to enum
            try:
                status_enum = MentoringRequestStatusEnum(status)
                conditions.append(MentoringRequest.status == status_enum)
            except ValueError:
                # If status is not a valid enum value, return empty result
                return []
        
        if conditions:
            query = query.where(and_(*conditions))
        
        # Apply sorting
        sort_field = getattr(MentoringRequest, sort_by, None)
        if sort_field is None:
            # Default to created_at if sort_by is invalid
            sort_field = MentoringRequest.created_at
        
        if sort_order == "asc":
            query = query.order_by(asc(sort_field))
        else:
            query = query.order_by(desc(sort_field))
        
        query = query.offset(skip).limit(limit)
        result = await db.execute(query)
        return result.scalars().all()

    @staticmethod
    async def get(
        db: AsyncSession,
        current_user_id: Optional[int] = None,
        request_id: Union[int, UUID] = None,
        is_admin: bool = False
    ) -> Optional[MentoringRequest]:
        """Get a single mentoring request"""
        query = select(MentoringRequest).options(
            selectinload(MentoringRequest.user)
        )
        
        if request_id:
            query = query.where(MentoringRequest.id == request_id)
        
        if not is_admin:
            # Non-admin users can only see their own requests
            if current_user_id:
                query = query.where(MentoringRequest.user_id == current_user_id)
            else:
                return None
        
        result = await db.execute(query)
        return result.scalar_one_or_none()

    @staticmethod
    async def create(db: AsyncSession, obj_in: MentoringRequestCreate) -> MentoringRequest:
        """Create a new mentoring request"""
        from server.user.models.user import User
        from server.user.enums.user_enums import UserTypeEnum
        
        data = obj_in.model_dump()
        
        # Validate that user exists
        if not data.get("user_id"):
            raise ValueError("User ID is required")
            
        user_result = await db.execute(select(User).where(User.id == data["user_id"]))
        user = user_result.scalar_one_or_none()
        if not user:
            raise ValueError(f"User with ID {data['user_id']} does not exist")
        
        # Check if user is already a mentor
        if user.type_ == UserTypeEnum.mentor:
            raise ValueError("User is already a mentor")
        
        # Check if user has set is_open_to_be_mentor to True
        if not user.is_open_to_be_mentor:
            raise ValueError("User must set is_open_to_be_mentor to True before creating a mentoring request")
        
        # Check if user already has a pending mentoring request
        existing_request = await db.execute(
            select(MentoringRequest).where(
                and_(
                    MentoringRequest.user_id == data["user_id"],
                    MentoringRequest.status == MentoringRequestStatusEnum.pending.value
                )
            )
        )
        if existing_request.scalar_one_or_none():
            raise ValueError("User already has a pending mentoring request")
        
        db_obj = MentoringRequest(**data)
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    @staticmethod
    async def update(
        db: AsyncSession,
        db_obj: MentoringRequest,
        obj_in: MentoringRequestUpdate
    ) -> MentoringRequest:
        """Update a mentoring request"""
        for field, value in obj_in.model_dump(exclude_unset=True).items():
            setattr(db_obj, field, value)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    @staticmethod
    async def remove(db: AsyncSession, request_id: Union[int, UUID]) -> Optional[MentoringRequest]:
        """Remove a mentoring request"""
        result = await db.execute(
            select(MentoringRequest).where(MentoringRequest.id == request_id)
        )
        db_obj = result.scalar_one_or_none()
        if db_obj:
            await db.delete(db_obj)
            await db.commit()
        return db_obj

    @staticmethod
    async def approve_request(
        db: AsyncSession,
        request_id: Union[int, UUID],
        admin_notes: Optional[str] = None
    ) -> Optional[MentoringRequest]:
        """Approve a mentoring request and change user type to mentor"""
        from server.user.models.user import User
        from server.user.enums.user_enums import UserTypeEnum
        
        result = await db.execute(
            select(MentoringRequest).options(selectinload(MentoringRequest.user))
            .where(MentoringRequest.id == request_id)
        )
        db_obj = result.scalar_one_or_none()
        
        if db_obj:
            # Update request status
            db_obj.status = MentoringRequestStatusEnum.approved
            if admin_notes:
                db_obj.admin_notes = admin_notes
            
            # Update user type to mentor
            if db_obj.user:
                # Log field change
                old_value = db_obj.user.type_
                new_value = UserTypeEnum.mentor
                if old_value != new_value:
                    logger.info(f"USER_FIELD_CHANGE: user_id={db_obj.user.id}, field=type_, old_value={old_value.value}, new_value={new_value.value}")
                
                db_obj.user.type_ = UserTypeEnum.mentor
            
            await db.commit()
            await db.refresh(db_obj)
            
            # Send email notification to user via EmailService
            try:
                from server.core.email.email_service import EmailService
                email_service = EmailService()
                await email_service.send_mentoring_request_approved(db_obj.user)
            except Exception as e:
                # Log error but don't fail the request approval
                import logging
                logging.error(f"Failed to send mentoring request approved email: {e}")

        return db_obj

    @staticmethod
    async def reject_request(
        db: AsyncSession,
        request_id: Union[int, UUID],
        admin_notes: Optional[str] = None
    ) -> Optional[MentoringRequest]:
        """Reject a mentoring request"""
        result = await db.execute(
            select(MentoringRequest).options(selectinload(MentoringRequest.user))
            .where(MentoringRequest.id == request_id)
        )
        db_obj = result.scalar_one_or_none()
        if db_obj:
            db_obj.status = MentoringRequestStatusEnum.rejected
            if admin_notes:
                db_obj.admin_notes = admin_notes
            await db.commit()
            await db.refresh(db_obj)
            
            # Send email notification to user via EmailService
            try:
                from server.core.email.email_service import EmailService
                email_service = EmailService()
                await email_service.send_mentoring_request_rejected(db_obj.user, admin_notes)
            except Exception as e:
                # Log error but don't fail the request rejection
                import logging
                logging.error(f"Failed to send mentoring request rejected email: {e}")

        return db_obj
