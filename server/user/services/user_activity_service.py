from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from typing import Optional
from datetime import date, datetime

from server.user.models.user import UserActivity


class UserActivityService:
    @staticmethod
    async def add_activity(
        db: AsyncSession,
        user_id: int,
        activity_date: Optional[date] = None,
        is_active: bool = True
    ) -> UserActivity:
        """
        Add or update user activity for a specific date.
        
        If a record exists for the user and date, updates last_activity_at.
        If no record exists, creates a new one.
        
        Args:
            db: Database session
            user_id: ID of the user
            activity_date: Date for the activity (defaults to today)
            is_active: Whether the user is active (defaults to True)
            
        Returns:
            UserActivity: The created or updated activity record
        """
        if activity_date is None:
            activity_date = date.today()
        
        # Try to find existing record for this user and date
        result = await db.execute(
            select(UserActivity).where(
                and_(
                    UserActivity.user_id == user_id,
                    UserActivity.date == activity_date
                )
            )
        )
        existing_activity = result.scalar_one_or_none()
        
        if existing_activity:
            # Update existing record
            existing_activity.last_activity_at = datetime.now()
            existing_activity.is_active = is_active
            await db.commit()
            await db.refresh(existing_activity)
            return existing_activity
        else:
            # Create new record
            new_activity = UserActivity(
                user_id=user_id,
                date=activity_date,
                is_active=is_active,
                last_activity_at=datetime.now()
            )
            db.add(new_activity)
            await db.commit()
            await db.refresh(new_activity)
            return new_activity
    
    @staticmethod
    async def get_user_activity_for_date(
        db: AsyncSession,
        user_id: int,
        activity_date: date
    ) -> Optional[UserActivity]:
        """
        Get user activity record for a specific date.
        
        Args:
            db: Database session
            user_id: ID of the user
            activity_date: Date to get activity for
            
        Returns:
            UserActivity or None if no record exists
        """
        result = await db.execute(
            select(UserActivity).where(
                and_(
                    UserActivity.user_id == user_id,
                    UserActivity.date == activity_date
                )
            )
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_user_activity_range(
        db: AsyncSession,
        user_id: int,
        start_date: date,
        end_date: date
    ) -> list[UserActivity]:
        """
        Get user activity records for a date range.
        
        Args:
            db: Database session
            user_id: ID of the user
            start_date: Start date (inclusive)
            end_date: End date (inclusive)
            
        Returns:
            List of UserActivity records
        """
        result = await db.execute(
            select(UserActivity).where(
                and_(
                    UserActivity.user_id == user_id,
                    UserActivity.date >= start_date,
                    UserActivity.date <= end_date
                )
            ).order_by(UserActivity.date)
        )
        return result.scalars().all()
