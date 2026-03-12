from typing import List, Optional, Tuple
from datetime import date, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc, func, text
from fastapi_pagination import Page, paginate

from server.user.models.user import UserActivity, UserRetentionStats
from server.user.schemas.retention_stats_schema import (
    UserRetentionStatsRead, 
    UserRetentionStatsFilters,
    RetentionRecalculationResponse
)


class RetentionStatsService:
    """Service for calculating and managing user retention statistics"""
    
    @staticmethod
    async def get_retention_stats(
        db: AsyncSession,
        filters: UserRetentionStatsFilters
    ) -> Page[UserRetentionStatsRead]:
        """
        Get user retention statistics with filters
        
        Args:
            db: Database session
            filters: Filter parameters (date_from, date_to, last_n_days)
            
        Returns:
            Paginated list of retention statistics
        """
        query = select(UserRetentionStats)
        
        # Apply date filters
        if filters.last_n_days:
            # Get last N days
            end_date = date.today()
            start_date = end_date - timedelta(days=filters.last_n_days - 1)
            query = query.where(
                and_(
                    UserRetentionStats.cohort_date >= start_date,
                    UserRetentionStats.cohort_date <= end_date
                )
            )
        else:
            # Use date_from and date_to filters
            if filters.date_from:
                query = query.where(UserRetentionStats.cohort_date >= filters.date_from)
            if filters.date_to:
                query = query.where(UserRetentionStats.cohort_date <= filters.date_to)
        
        # Order by cohort date descending
        query = query.order_by(desc(UserRetentionStats.cohort_date))
        
        # Execute query
        result = await db.execute(query)
        stats = result.scalars().all()
        
        # Convert to Pydantic models
        stats_read = [UserRetentionStatsRead.model_validate(stat) for stat in stats]
        
        # Apply pagination
        return paginate(stats_read)
    
    @staticmethod
    async def get_retention_stats_list(
        db: AsyncSession,
        filters: UserRetentionStatsFilters
    ) -> List[UserRetentionStatsRead]:
        """
        Get retention statistics as a simple list (without pagination).
        Useful for chart data and summary calculations.
        """
        # Build query
        query = select(UserRetentionStats)
        
        # Apply filters
        if filters.date_from:
            query = query.where(UserRetentionStats.cohort_date >= filters.date_from)
        
        if filters.date_to:
            query = query.where(UserRetentionStats.cohort_date <= filters.date_to)
        
        if filters.last_n_days:
            today = date.today()
            start_date = today - timedelta(days=filters.last_n_days - 1)
            query = query.where(UserRetentionStats.cohort_date >= start_date)
        
        # Order by cohort date descending
        query = query.order_by(desc(UserRetentionStats.cohort_date))
        
        # Execute query
        result = await db.execute(query)
        stats = result.scalars().all()
        
        # Convert to Pydantic models
        return [UserRetentionStatsRead.model_validate(stat) for stat in stats]
    
    @staticmethod
    async def calculate_retention_for_date(
        db: AsyncSession,
        target_date: date
    ) -> Optional[UserRetentionStatsRead]:
        """
        Calculate retention statistics for a specific cohort date
        
        Args:
            db: Database session
            target_date: Cohort date to calculate retention for
            
        Returns:
            UserRetentionStatsRead object or None if no data
        """
        # Get users who first became active on target_date
        cohort_users_query = select(UserActivity.user_id).where(
            and_(
                UserActivity.date == target_date,
                UserActivity.is_active == True
            )
        ).distinct()
        
        cohort_result = await db.execute(cohort_users_query)
        cohort_users = [row[0] for row in cohort_result.fetchall()]
        
        if not cohort_users:
            return None
        
        cohort_size = len(cohort_users)
        
        # Calculate retention rates
        retention_rates = {}
        
        for days in [1, 7, 30]:
            retention_date = target_date + timedelta(days=days)
            
            # Count users who were active on retention_date
            retained_users_query = select(func.count(UserActivity.user_id.distinct())).where(
                and_(
                    UserActivity.user_id.in_(cohort_users),
                    UserActivity.date == retention_date,
                    UserActivity.is_active == True
                )
            )
            
            retained_result = await db.execute(retained_users_query)
            retained_count = retained_result.scalar() or 0
            
            # Calculate retention rate as percentage
            retention_rate = round((retained_count / cohort_size) * 100, 2) if cohort_size > 0 else 0.0
            retention_rates[f'day{days}_retention_rate'] = retention_rate
        
        # Check if stats already exist for this date
        existing_stats = await db.execute(
            select(UserRetentionStats).where(UserRetentionStats.cohort_date == target_date)
        )
        existing_stat = existing_stats.scalar_one_or_none()
        
        if existing_stat:
            # Update existing stats
            existing_stat.day1_retention_rate = retention_rates['day1_retention_rate']
            existing_stat.day7_retention_rate = retention_rates['day7_retention_rate']
            existing_stat.day30_retention_rate = retention_rates['day30_retention_rate']
            
            await db.commit()
            await db.refresh(existing_stat)
            return UserRetentionStatsRead.model_validate(existing_stat)
        else:
            # Create new stats
            new_stats = UserRetentionStats(
                cohort_date=target_date,
                day1_retention_rate=retention_rates['day1_retention_rate'],
                day7_retention_rate=retention_rates['day7_retention_rate'],
                day30_retention_rate=retention_rates['day30_retention_rate']
            )
            
            db.add(new_stats)
            await db.commit()
            await db.refresh(new_stats)
            return UserRetentionStatsRead.model_validate(new_stats)
    
    @staticmethod
    async def recalculate_retention_for_period(
        db: AsyncSession,
        days_back: int
    ) -> RetentionRecalculationResponse:
        """
        Recalculate retention statistics for a period
        
        Args:
            db: Database session
            days_back: Number of days to recalculate
            
        Returns:
            RetentionRecalculationResponse with results
        """
        end_date = date.today() - timedelta(days=1)  # Yesterday
        start_date = end_date - timedelta(days=days_back - 1)
        
        cohorts_updated = 0
        
        # Process each day in the period
        current_date = start_date
        while current_date <= end_date:
            try:
                result = await RetentionStatsService.calculate_retention_for_date(db, current_date)
                if result:
                    cohorts_updated += 1
            except Exception as e:
                # Log error but continue processing other dates
                print(f"Error calculating retention for {current_date}: {e}")
            
            current_date += timedelta(days=1)
        
        return RetentionRecalculationResponse(
            message=f"Retention recalculation completed for {days_back} days",
            days_processed=days_back,
            cohorts_updated=cohorts_updated
        )
