from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List
from datetime import date, datetime


class SessionDailyStatsBase(BaseModel):
    date: date
    total_sessions: int
    active_sessions: int
    completed_sessions: int
    avg_session_duration: Optional[float] = None
    median_session_duration: Optional[float] = None
    min_session_duration: Optional[float] = None
    max_session_duration: Optional[float] = None
    unique_users: int


class SessionDailyStatsRead(SessionDailyStatsBase):
    id: int
    created_at: datetime
    updated_on: datetime

    model_config = ConfigDict(from_attributes=True)


class SessionDailyStatsListResponse(BaseModel):
    items: List[SessionDailyStatsRead]
    total: int
    page: int
    size: int
    pages: int


class SessionDailyStatsFilters(BaseModel):
    date_from: Optional[date] = Field(None, description="Start date filter (YYYY-MM-DD)")
    date_to: Optional[date] = Field(None, description="End date filter (YYYY-MM-DD)")
    last_n_days: Optional[int] = Field(None, description="Get last N days (overrides date_from/date_to)")


class SessionStatsAverages(BaseModel):
    """Average values for session statistics over a period"""
    period_start: date
    period_end: date
    total_days: int
    
    # Average values
    avg_total_sessions: float
    avg_active_sessions: float
    avg_completed_sessions: float
    avg_unique_users: float
    
    # Duration averages (in seconds)
    avg_session_duration: Optional[int] = None
    median_session_duration: Optional[int] = None
    min_session_duration: Optional[int] = None
    max_session_duration: Optional[int] = None
    
    # Duration averages (in minutes for display)
    avg_session_duration_minutes: Optional[float] = None
    median_session_duration_minutes: Optional[float] = None
    min_session_duration_minutes: Optional[float] = None
    max_session_duration_minutes: Optional[float] = None
    
    # Totals
    total_sessions: int
    total_active_sessions: int
    total_completed_sessions: int
    total_unique_users: int