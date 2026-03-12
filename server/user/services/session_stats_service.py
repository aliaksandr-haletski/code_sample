from typing import List, Optional, Tuple
from datetime import date, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc
from fastapi_pagination import Page, paginate

from server.user.models.user import SessionDailyStats
from server.user.schemas.session_stats_schema import SessionDailyStatsRead, SessionDailyStatsFilters, SessionStatsAverages


class SessionStatsService:
    """Service for managing session daily statistics"""
    
    @staticmethod
    async def get_session_stats(
        db: AsyncSession,
        filters: SessionDailyStatsFilters
    ) -> Page[SessionDailyStatsRead]:
        """
        Get session daily statistics with filters
        
        Args:
            db: Database session
            filters: Filter parameters (date_from, date_to, last_n_days)
            
        Returns:
            Paginated list of session statistics
        """
        query = select(SessionDailyStats)
        
        # Apply date filters
        if filters.last_n_days:
            # Get last N days
            end_date = date.today()
            start_date = end_date - timedelta(days=filters.last_n_days - 1)
            query = query.where(
                and_(
                    SessionDailyStats.date >= start_date,
                    SessionDailyStats.date <= end_date
                )
            )
        else:
            # Use date_from and date_to filters
            if filters.date_from:
                query = query.where(SessionDailyStats.date >= filters.date_from)
            if filters.date_to:
                query = query.where(SessionDailyStats.date <= filters.date_to)
        
        # Order by date descending (newest first)
        query = query.order_by(desc(SessionDailyStats.date))
        
        # Execute query
        result = await db.execute(query)
        stats = result.scalars().all()
        
        # Convert to Pydantic models
        stats_read = [SessionDailyStatsRead.model_validate(stat) for stat in stats]
        
        # Apply pagination (handled automatically by fastapi-pagination)
        return paginate(stats_read)
    
    @staticmethod
    async def get_session_stats_by_date(
        db: AsyncSession,
        target_date: date
    ) -> Optional[SessionDailyStatsRead]:
        """
        Get session statistics for a specific date
        
        Args:
            db: Database session
            target_date: Date to get statistics for
            
        Returns:
            Session statistics for the date or None if not found
        """
        query = select(SessionDailyStats).where(SessionDailyStats.date == target_date)
        result = await db.execute(query)
        stat = result.scalar_one_or_none()
        
        if stat:
            return SessionDailyStatsRead.model_validate(stat)
        return None
    
    @staticmethod
    async def get_latest_session_stats(
        db: AsyncSession,
        limit: int = 10
    ) -> List[SessionDailyStatsRead]:
        """
        Get latest session statistics
        
        Args:
            db: Database session
            limit: Number of latest records to return
            
        Returns:
            List of latest session statistics
        """
        query = (
            select(SessionDailyStats)
            .order_by(desc(SessionDailyStats.date))
            .limit(limit)
        )
        
        result = await db.execute(query)
        stats = result.scalars().all()
        
        return [SessionDailyStatsRead.model_validate(stat) for stat in stats]
    
    @staticmethod
    async def get_session_stats_averages(
        db: AsyncSession,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None,
        last_n_days: Optional[int] = None
    ) -> SessionStatsAverages:
        """
        Get average session statistics for a period
        
        Args:
            db: Database session
            date_from: Start date filter
            date_to: End date filter
            last_n_days: Get last N days (overrides date_from/date_to)
            
        Returns:
            Average session statistics for the period
        """
        query = select(SessionDailyStats)
        
        # Apply date filters
        if last_n_days:
            # Get last N days
            end_date = date.today()
            start_date = end_date - timedelta(days=last_n_days - 1)
            query = query.where(
                and_(
                    SessionDailyStats.date >= start_date,
                    SessionDailyStats.date <= end_date
                )
            )
        else:
            # Use date_from and date_to filters
            if date_from:
                query = query.where(SessionDailyStats.date >= date_from)
            if date_to:
                query = query.where(SessionDailyStats.date <= date_to)
        
        # Order by date
        query = query.order_by(SessionDailyStats.date)
        
        # Execute query
        result = await db.execute(query)
        stats = result.scalars().all()
        
        if not stats:
            # Return empty averages if no data
            end_date = date.today()
            start_date = end_date - timedelta(days=last_n_days - 1) if last_n_days else date_from or end_date
            return SessionStatsAverages(
                period_start=start_date,
                period_end=end_date,
                total_days=0,
                avg_total_sessions=0.0,
                avg_active_sessions=0.0,
                avg_completed_sessions=0.0,
                avg_unique_users=0.0,
                total_sessions=0,
                total_active_sessions=0,
                total_completed_sessions=0,
                total_unique_users=0
            )
        
        # Calculate totals
        total_sessions = sum(stat.total_sessions for stat in stats)
        total_active_sessions = sum(stat.active_sessions for stat in stats)
        total_completed_sessions = sum(stat.completed_sessions for stat in stats)
        total_unique_users = sum(stat.unique_users for stat in stats)
        
        # Calculate averages
        total_days = len(stats)
        avg_total_sessions = total_sessions / total_days
        avg_active_sessions = total_active_sessions / total_days
        avg_completed_sessions = total_completed_sessions / total_days
        avg_unique_users = total_unique_users / total_days
        
        # Calculate duration averages (only for non-null values)
        duration_values = [stat.avg_session_duration for stat in stats if stat.avg_session_duration is not None]
        median_duration_values = [stat.median_session_duration for stat in stats if stat.median_session_duration is not None]
        min_duration_values = [stat.min_session_duration for stat in stats if stat.min_session_duration is not None]
        max_duration_values = [stat.max_session_duration for stat in stats if stat.max_session_duration is not None]
        
        avg_session_duration = round(sum(duration_values) / len(duration_values)) if duration_values else None
        median_session_duration = round(sum(median_duration_values) / len(median_duration_values)) if median_duration_values else None
        min_session_duration = min(min_duration_values) if min_duration_values else None
        max_session_duration = max(max_duration_values) if max_duration_values else None
        
        # Convert to minutes for display
        avg_session_duration_minutes = avg_session_duration / 60 if avg_session_duration else None
        median_session_duration_minutes = median_session_duration / 60 if median_session_duration else None
        min_session_duration_minutes = min_session_duration / 60 if min_session_duration else None
        max_session_duration_minutes = max_session_duration / 60 if max_session_duration else None
        
        # Determine period dates
        period_start = stats[0].date
        period_end = stats[-1].date
        
        return SessionStatsAverages(
            period_start=period_start,
            period_end=period_end,
            total_days=total_days,
            avg_total_sessions=round(avg_total_sessions, 2),
            avg_active_sessions=round(avg_active_sessions, 2),
            avg_completed_sessions=round(avg_completed_sessions, 2),
            avg_unique_users=round(avg_unique_users, 2),
            avg_session_duration=avg_session_duration,
            median_session_duration=median_session_duration,
            min_session_duration=min_session_duration,
            max_session_duration=max_session_duration,
            avg_session_duration_minutes=round(avg_session_duration_minutes, 2) if avg_session_duration_minutes else None,
            median_session_duration_minutes=round(median_session_duration_minutes, 2) if median_session_duration_minutes else None,
            min_session_duration_minutes=round(min_session_duration_minutes, 2) if min_session_duration_minutes else None,
            max_session_duration_minutes=round(max_session_duration_minutes, 2) if max_session_duration_minutes else None,
            total_sessions=total_sessions,
            total_active_sessions=total_active_sessions,
            total_completed_sessions=total_completed_sessions,
            total_unique_users=total_unique_users
        )