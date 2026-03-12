from pydantic import BaseModel, ConfigDict
from typing import Optional


class SystemStatsResponse(BaseModel):
    """System-wide statistics for admin dashboard"""
    
    # User statistics
    total_users: int
    total_mentors: int
    total_students: int
    students_with_mentors: int
    students_without_mentors: int
    total_mentor_students: int  # Users who are both mentors and students
    
    # Session statistics
    average_session_duration_minutes: Optional[float] = None
    
    # User activity statistics
    daily_active_users: Optional[int] = None  # DAU - users active today
    weekly_active_users: Optional[int] = None  # WAU - users active in last 7 days
    
    # Additional system metrics (for future expansion)
    total_books: Optional[int] = None
    total_homeworks: Optional[int] = None
    total_messages: Optional[int] = None
    
    model_config = ConfigDict(from_attributes=True)
