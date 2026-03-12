import logging
from typing import List, Optional
from datetime import date, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel

from server.core.postgres.setup_db import get_session
from server.user.services.retention_stats_service import RetentionStatsService
from server.user.schemas.retention_stats_schema import (
    UserRetentionStatsRead, 
    UserRetentionStatsListResponse,
    UserRetentionStatsFilters,
    RetentionRecalculationRequest,
    RetentionRecalculationResponse
)
from server.user.services.jwt_auth_service import jwt_auth
from server.user.enums.user_enums import UserTypeEnum

logger = logging.getLogger(__name__)

router = APIRouter()


# Pydantic models for frontend chart data
class RetentionChartData(BaseModel):
    """Data structure for retention chart"""
    labels: List[str]  # Date labels (DD.MM format)
    day1_data: List[float]  # Day 1 retention percentages
    day7_data: List[float]  # Day 7 retention percentages  
    day30_data: List[float]  # Day 30 retention percentages
    period_start: date
    period_end: date
    total_days: int


class RetentionSummary(BaseModel):
    """Summary statistics for retention data"""
    period_start: date
    period_end: date
    total_days: int
    records_count: int
    average_day1_retention: float
    average_day7_retention: float
    average_day30_retention: float
    best_day1_retention: float
    best_day7_retention: float
    best_day30_retention: float
    day1_retention_count: int
    day7_retention_count: int
    day30_retention_count: int


@router.get("/", response_model=List[UserRetentionStatsRead])
async def get_retention_stats(
    date_from: Optional[date] = Query(None, description="Start date filter (YYYY-MM-DD)"),
    date_to: Optional[date] = Query(None, description="End date filter (YYYY-MM-DD)"),
    last_n_days: Optional[int] = Query(None, description="Get last N days (overrides date_from/date_to)"),
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """
    Get user retention statistics with filters.
    Only accessible by admin users.
    
    Query Parameters:
    - date_from: Start date filter (YYYY-MM-DD)
    - date_to: End date filter (YYYY-MM-DD)  
    - last_n_days: Get last N days (overrides date_from/date_to)
    
    Returns:
    - List of retention statistics
    """
    try:
        current_user = user_permissions.get("user")
        
        # Check if user is admin
        if current_user.type_ != UserTypeEnum.admin:
            raise HTTPException(status_code=403, detail="Access denied. Admin privileges required.")
        
        # Create filters object
        filters = UserRetentionStatsFilters(
            date_from=date_from,
            date_to=date_to,
            last_n_days=last_n_days
        )
        
        # Get retention statistics
        retention_stats = await RetentionStatsService.get_retention_stats_list(session, filters)
        
        return retention_stats
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get retention statistics: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to get retention statistics")


@router.post("/recalculate", response_model=RetentionRecalculationResponse)
async def recalculate_retention(
    request: RetentionRecalculationRequest,
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """
    Manually recalculate retention statistics for a period.
    Only accessible by admin users.
    
    Request Body:
    - days_back: Number of days to recalculate (1-90)
    
    Returns:
    - RetentionRecalculationResponse with results
    """
    try:
        current_user = user_permissions.get("user")
        
        # Check if user is admin
        if current_user.type_ != UserTypeEnum.admin:
            raise HTTPException(status_code=403, detail="Access denied. Admin privileges required.")
        
        # Recalculate retention statistics
        result = await RetentionStatsService.recalculate_retention_for_period(
            session, 
            request.days_back
        )
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to recalculate retention statistics: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to recalculate retention statistics")


@router.get("/chart", response_model=RetentionChartData)
async def get_retention_chart_data(
    days: int = Query(45, ge=1, le=90, description="Number of days to retrieve (default: 45, max: 90)"),
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """
    Get retention chart data for frontend visualization.
    Returns data formatted for chart libraries (Chart.js, etc.).
    Only accessible by admin users.
    
    Query Parameters:
    - days: Number of days to retrieve (default: 45, max: 90)
    
    Returns:
    - RetentionChartData with labels and data arrays ready for charting
    """
    try:
        current_user = user_permissions.get("user")
        
        # Check if user is admin
        if current_user.type_ != UserTypeEnum.admin:
            raise HTTPException(status_code=403, detail="Access denied. Admin privileges required.")
        
        # Calculate date range
        today = date.today()
        start_date = today - timedelta(days=days-1)
        
        # Get retention data
        filters = UserRetentionStatsFilters(
            date_from=start_date,
            date_to=today
        )
        
        retention_stats = await RetentionStatsService.get_retention_stats_list(session, filters)
        
        # Convert to chart format
        labels = []
        day1_data = []
        day7_data = []
        day30_data = []
        
        # Create dictionary for quick lookup
        retention_dict = {item.cohort_date: item for item in retention_stats}
        
        # Generate data for each day in the range
        current_date = start_date
        for i in range(days):
            labels.append(current_date.strftime("%d.%m"))
            
            if current_date in retention_dict:
                stats = retention_dict[current_date]
                day1_data.append(stats.day1_retention_rate or 0.0)
                day7_data.append(stats.day7_retention_rate or 0.0)
                day30_data.append(stats.day30_retention_rate or 0.0)
            else:
                day1_data.append(0.0)
                day7_data.append(0.0)
                day30_data.append(0.0)
            
            current_date += timedelta(days=1)
        
        return RetentionChartData(
            labels=labels,
            day1_data=day1_data,
            day7_data=day7_data,
            day30_data=day30_data,
            period_start=start_date,
            period_end=today,
            total_days=days
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get retention chart data: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to get retention chart data")


@router.get("/summary", response_model=RetentionSummary)
async def get_retention_summary(
    days: int = Query(30, ge=1, le=90, description="Number of days to analyze (default: 30, max: 90)"),
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """
    Get retention summary statistics for the specified period.
    Perfect for displaying key metrics in dashboard widgets.
    Only accessible by admin users.
    
    Query Parameters:
    - days: Number of days to analyze (default: 30, max: 90)
    
    Returns:
    - RetentionSummary with aggregated retention metrics
    """
    try:
        current_user = user_permissions.get("user")
        
        # Check if user is admin
        if current_user.type_ != UserTypeEnum.admin:
            raise HTTPException(status_code=403, detail="Access denied. Admin privileges required.")
        
        # Calculate date range
        today = date.today()
        start_date = today - timedelta(days=days-1)
        
        # Get retention data
        filters = UserRetentionStatsFilters(
            date_from=start_date,
            date_to=today
        )
        
        retention_stats = await RetentionStatsService.get_retention_stats_list(session, filters)
        records = retention_stats
        
        if not records:
            return RetentionSummary(
                period_start=start_date,
                period_end=today,
                total_days=days,
                records_count=0,
                average_day1_retention=0.0,
                average_day7_retention=0.0,
                average_day30_retention=0.0,
                best_day1_retention=0.0,
                best_day7_retention=0.0,
                best_day30_retention=0.0,
                day1_retention_count=0,
                day7_retention_count=0,
                day30_retention_count=0
            )
        
        # Calculate statistics
        day1_rates = [r.day1_retention_rate for r in records if r.day1_retention_rate is not None]
        day7_rates = [r.day7_retention_rate for r in records if r.day7_retention_rate is not None]
        day30_rates = [r.day30_retention_rate for r in records if r.day30_retention_rate is not None]
        
        return RetentionSummary(
            period_start=start_date,
            period_end=today,
            total_days=days,
            records_count=len(records),
            average_day1_retention=round(sum(day1_rates) / len(day1_rates), 2) if day1_rates else 0.0,
            average_day7_retention=round(sum(day7_rates) / len(day7_rates), 2) if day7_rates else 0.0,
            average_day30_retention=round(sum(day30_rates) / len(day30_rates), 2) if day30_rates else 0.0,
            best_day1_retention=max(day1_rates) if day1_rates else 0.0,
            best_day7_retention=max(day7_rates) if day7_rates else 0.0,
            best_day30_retention=max(day30_rates) if day30_rates else 0.0,
            day1_retention_count=len(day1_rates),
            day7_retention_count=len(day7_rates),
            day30_retention_count=len(day30_rates)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get retention summary: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to get retention summary")


@router.get("/latest", response_model=List[UserRetentionStatsRead])
async def get_latest_retention_stats(
    limit: int = Query(10, ge=1, le=50, description="Number of latest records to return (default: 10, max: 50)"),
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """
    Get latest retention statistics records.
    Useful for displaying recent retention trends.
    Only accessible by admin users.
    
    Query Parameters:
    - limit: Number of latest records to return (default: 10, max: 50)
    
    Returns:
    - List of latest retention statistics records
    """
    try:
        current_user = user_permissions.get("user")
        
        # Check if user is admin
        if current_user.type_ != UserTypeEnum.admin:
            raise HTTPException(status_code=403, detail="Access denied. Admin privileges required.")
        
        # Get latest retention statistics
        filters = UserRetentionStatsFilters(last_n_days=limit)
        retention_stats = await RetentionStatsService.get_retention_stats_list(session, filters)
        
        return retention_stats
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get latest retention statistics: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to get latest retention statistics")
