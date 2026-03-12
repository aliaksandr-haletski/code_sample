import logging
from typing import Optional
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi_pagination import Page

from server.core.postgres.setup_db import get_session
from server.user.services.session_stats_service import SessionStatsService
from server.user.schemas.session_stats_schema import (
    SessionDailyStatsRead, 
    SessionDailyStatsListResponse,
    SessionDailyStatsFilters,
    SessionStatsAverages
)
from server.user.services.jwt_auth_service import jwt_auth
from server.user.enums.user_enums import UserTypeEnum

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/", response_model=Page[SessionDailyStatsRead])
async def get_session_stats(
    date_from: Optional[date] = Query(None, description="Start date filter (YYYY-MM-DD)"),
    date_to: Optional[date] = Query(None, description="End date filter (YYYY-MM-DD)"),
    last_n_days: Optional[int] = Query(None, description="Get last N days (overrides date_from/date_to)"),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(50, ge=1, le=100, description="Page size"),
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """
    Get session daily statistics with filters.
    Only accessible by admin users.
    
    Query Parameters:
    - date_from: Start date filter (YYYY-MM-DD)
    - date_to: End date filter (YYYY-MM-DD)  
    - last_n_days: Get last N days (overrides date_from/date_to)
    - page: Page number (default: 1)
    - size: Page size (default: 50, max: 100)
    
    Returns:
    - Paginated list of session daily statistics
    """
    try:
        current_user = user_permissions.get("user")
        
        # Check if user is admin
        if current_user.type_ != UserTypeEnum.admin:
            raise HTTPException(status_code=403, detail="Access denied. Admin privileges required.")
        
        # Create filters object
        filters = SessionDailyStatsFilters(
            date_from=date_from,
            date_to=date_to,
            last_n_days=last_n_days
        )
        
        # Get session statistics
        session_stats = await SessionStatsService.get_session_stats(session, filters)
        
        return session_stats
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get session statistics: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to get session statistics")


@router.get("/latest", response_model=list[SessionDailyStatsRead])
async def get_latest_session_stats(
    limit: int = Query(10, ge=1, le=100, description="Number of latest records to return"),
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """
    Get latest session daily statistics.
    Only accessible by admin users.
    
    Query Parameters:
    - limit: Number of latest records to return (default: 10, max: 100)
    
    Returns:
    - List of latest session daily statistics
    """
    try:
        current_user = user_permissions.get("user")
        
        # Check if user is admin
        if current_user.type_ != UserTypeEnum.admin:
            raise HTTPException(status_code=403, detail="Access denied. Admin privileges required.")
        
        # Get latest session statistics
        latest_stats = await SessionStatsService.get_latest_session_stats(session, limit)
        
        return latest_stats
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get latest session statistics: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to get latest session statistics")


@router.get("/date/{target_date}", response_model=SessionDailyStatsRead)
async def get_session_stats_by_date(
    target_date: date,
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """
    Get session daily statistics for a specific date.
    Only accessible by admin users.
    
    Path Parameters:
    - target_date: Date to get statistics for (YYYY-MM-DD)
    
    Returns:
    - Session daily statistics for the specified date
    """
    try:
        current_user = user_permissions.get("user")
        
        # Check if user is admin
        if current_user.type_ != UserTypeEnum.admin:
            raise HTTPException(status_code=403, detail="Access denied. Admin privileges required.")
        
        # Get session statistics for the date
        stats = await SessionStatsService.get_session_stats_by_date(session, target_date)
        
        if not stats:
            raise HTTPException(status_code=404, detail=f"No session statistics found for date {target_date}")
        
        return stats
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get session statistics for date {target_date}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to get session statistics for the specified date")


@router.get("/averages", response_model=SessionStatsAverages)
async def get_session_stats_averages(
    date_from: Optional[date] = Query(None, description="Start date filter (YYYY-MM-DD)"),
    date_to: Optional[date] = Query(None, description="End date filter (YYYY-MM-DD)"),
    last_n_days: Optional[int] = Query(None, description="Get last N days (overrides date_from/date_to)"),
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """
    Get average session statistics for a period.
    Perfect for displaying summary data in admin dashboard.
    Only accessible by admin users.
    
    Query Parameters:
    - date_from: Start date filter (YYYY-MM-DD)
    - date_to: End date filter (YYYY-MM-DD)  
    - last_n_days: Get last N days (overrides date_from/date_to)
    
    Returns:
    - Average session statistics for the specified period including:
      * Average values per day (sessions, users, etc.)
      * Duration averages in both seconds and minutes
      * Total values for the period
      * Period information (start/end dates, total days)
    """
    try:
        current_user = user_permissions.get("user")
        
        # Check if user is admin
        if current_user.type_ != UserTypeEnum.admin:
            raise HTTPException(status_code=403, detail="Access denied. Admin privileges required.")
        
        # Get average session statistics
        averages = await SessionStatsService.get_session_stats_averages(
            session, 
            date_from=date_from, 
            date_to=date_to, 
            last_n_days=last_n_days
        )
        
        return averages
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get session statistics averages: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to get session statistics averages")
