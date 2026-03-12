from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime


class ClosedSessionInfo(BaseModel):
    """Information about a closed session"""
    session_id: int
    user_id: int
    session_start: datetime
    last_activity: datetime
    session_end: datetime
    duration_seconds: int


class CloseInactiveSessionsResponse(BaseModel):
    """Response for close inactive sessions endpoint"""
    success: bool
    message: str
    timeout_minutes: int
    cutoff_time: datetime
    total_found: int
    total_closed: int
    closed_sessions: List[ClosedSessionInfo]
    execution_time_seconds: float
