import logging
from typing import Optional, Sequence
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from sqlalchemy.orm import selectinload

from server.user.models.user import Notification, User
from server.user.schemas.notification_schema import NotificationCreate, NotificationUpdate, NotificationRead

logger = logging.getLogger(__name__)


class NotificationService:
    """Service for Notification operations"""
    
    @staticmethod
    async def get_multi(
        db: AsyncSession,
        user_id: Optional[int] = None,
        is_read: Optional[bool] = None,
        is_active: Optional[bool] = None,
        skip: int = 0,
        limit: int = 100
    ) -> Sequence[Notification]:
        """Get multiple notifications with optional filtering"""
        query = select(Notification).options(
            selectinload(Notification.user),
            selectinload(Notification.homework),
            selectinload(Notification.question)
        )
        
        conditions = []
        
        if user_id is not None:
            conditions.append(Notification.user_id == user_id)
        
        if is_read is not None:
            conditions.append(Notification.is_read == is_read)
        
        if is_active is not None:
            conditions.append(Notification.is_active == is_active)
        
        if conditions:
            query = query.where(and_(*conditions))
        
        query = query.order_by(Notification.created_at.desc()).offset(skip).limit(limit)
        
        result = await db.execute(query)
        return result.scalars().all()
    
    @staticmethod
    async def get_by_id(db: AsyncSession, notification_id: int) -> Optional[Notification]:
        """Get notification by ID"""
        query = select(Notification).options(
            selectinload(Notification.user),
            selectinload(Notification.homework),
            selectinload(Notification.question)
        ).where(Notification.id == notification_id)
        result = await db.execute(query)
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_user_notifications(
        db: AsyncSession, 
        user_id: int, 
        is_read: Optional[bool] = None
    ) -> Sequence[Notification]:
        """Get notifications for a specific user"""
        conditions = [
            Notification.user_id == user_id,
            Notification.is_active == True
        ]
        
        if is_read is not None:
            conditions.append(Notification.is_read == is_read)
        
        query = (
            select(Notification)
            .options(
                selectinload(Notification.user),
                selectinload(Notification.homework),
                selectinload(Notification.question)
            )
            .where(and_(*conditions))
            .order_by(Notification.created_at.desc())
        )
        
        result = await db.execute(query)
        return result.scalars().all()
    
    @staticmethod
    async def create(db: AsyncSession, obj_in: NotificationCreate, user_id: int) -> Notification:
        """Create new notification"""
        notification_data = obj_in.model_dump()
        notification_data['user_id'] = user_id
        
        db_obj = Notification(**notification_data)
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        
        logger.info(f"Created notification {db_obj.id} for user {user_id}")
        return db_obj
    
    @staticmethod
    async def update(db: AsyncSession, db_obj: Notification, obj_in: NotificationUpdate) -> Notification:
        """Update notification"""
        update_data = obj_in.model_dump(exclude_unset=True)
        
        for field, value in update_data.items():
            setattr(db_obj, field, value)
        
        await db.commit()
        await db.refresh(db_obj)
        
        logger.info(f"Updated notification {db_obj.id}")
        return db_obj
    
    @staticmethod
    async def mark_as_read(db: AsyncSession, notification_id: int, user_id: int) -> Optional[Notification]:
        """Mark notification as read"""
        query = select(Notification).where(
            and_(
                Notification.id == notification_id,
                Notification.user_id == user_id
            )
        )
        result = await db.execute(query)
        notification = result.scalar_one_or_none()
        
        if notification:
            notification.is_read = True
            await db.commit()
            await db.refresh(notification)
            logger.info(f"Marked notification {notification_id} as read for user {user_id}")
        
        return notification
    
    @staticmethod
    async def mark_all_as_read(db: AsyncSession, user_id: int) -> int:
        """Mark all notifications as read for a user"""
        query = select(Notification).where(
            and_(
                Notification.user_id == user_id,
                Notification.is_read == False
            )
        )
        result = await db.execute(query)
        notifications = result.scalars().all()
        
        count = 0
        for notification in notifications:
            notification.is_read = True
            count += 1
        
        if count > 0:
            await db.commit()
            logger.info(f"Marked {count} notifications as read for user {user_id}")
        
        return count
    
    @staticmethod
    async def delete(db: AsyncSession, notification_id: int, user_id: int) -> bool:
        """Delete notification (soft delete by setting is_active=False)"""
        query = select(Notification).where(
            and_(
                Notification.id == notification_id,
                Notification.user_id == user_id
            )
        )
        result = await db.execute(query)
        notification = result.scalar_one_or_none()
        
        if notification:
            notification.is_active = False
            await db.commit()
            logger.info(f"Soft deleted notification {notification_id} for user {user_id}")
            return True
        
        return False
    
    @staticmethod
    async def get_unread_count(db: AsyncSession, user_id: int) -> int:
        """Get count of unread notifications for a user"""
        query = select(Notification).where(
            and_(
                Notification.user_id == user_id,
                Notification.is_read == False,
                Notification.is_active == True
            )
        )
        result = await db.execute(query)
        notifications = result.scalars().all()
        return len(notifications)
    
    @staticmethod
    async def validate_user_access(db: AsyncSession, notification_id: int, user_id: int) -> bool:
        """Validate that user has access to the notification"""
        query = select(Notification).where(
            and_(
                Notification.id == notification_id,
                Notification.user_id == user_id,
                Notification.is_active == True
            )
        )
        result = await db.execute(query)
        notification = result.scalar_one_or_none()
        return notification is not None
