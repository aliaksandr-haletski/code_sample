from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import date, datetime


class UserRetentionStatsRead(BaseModel):
    """User retention statistics read schema"""
    id: int
    cohort_date: date
    day1_retention_rate: Optional[float] = None
    day7_retention_rate: Optional[float] = None
    day30_retention_rate: Optional[float] = None
    created_at: datetime
    updated_on: datetime

    model_config = ConfigDict(from_attributes=True)


class UserRetentionStatsListResponse(BaseModel):
    """List response for retention statistics"""
    items: List[UserRetentionStatsRead]
    total: int
    page: int
    size: int
    pages: int


class UserRetentionStatsFilters(BaseModel):
    """Filters for retention statistics"""
    date_from: Optional[date] = Field(None, description="Start date filter (YYYY-MM-DD)")
    date_to: Optional[date] = Field(None, description="End date filter (YYYY-MM-DD)")
    last_n_days: Optional[int] = Field(None, description="Get last N days (overrides date_from/date_to)")


class RetentionRecalculationRequest(BaseModel):
    """Request schema for manual retention recalculation"""
    days_back: int = Field(30, ge=1, le=90, description="Number of days to recalculate (1-90)")


class RetentionRecalculationResponse(BaseModel):
    """Response schema for retention recalculation"""
    message: str
    days_processed: int
    cohorts_updated: int
