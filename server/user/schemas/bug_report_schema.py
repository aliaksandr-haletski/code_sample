from pydantic import BaseModel, ConfigDict, Field
from typing import Optional
from datetime import datetime
from server.user.enums.user_enums import BugReportStatusEnum, BugReportSeverityEnum


class BugReportBase(BaseModel):
    """Base schema for bug report"""
    description: str = Field(..., description="Description of the problem")
    severity: BugReportSeverityEnum = Field(..., description="Severity level of the bug report")
    book_id: Optional[int] = Field(None, description="Book ID if the error is related to a specific book")
    chapter_id: Optional[int] = Field(None, description="Chapter ID if the error is related to a specific chapter")
    verse_id: Optional[int] = Field(None, description="Verse ID if the error is related to a specific verse")


class BugReportCreate(BugReportBase):
    """Schema for creating a bug report"""
    pass


class BugReportUpdate(BaseModel):
    """Schema for updating a bug report (only status and severity can be updated by admins)"""
    status: Optional[BugReportStatusEnum] = Field(None, description="Status of the bug report")
    severity: Optional[BugReportSeverityEnum] = Field(None, description="Severity level of the bug report")


class BugReportRead(BugReportBase):
    """Schema for reading a bug report"""
    id: int
    user_id: int
    status: BugReportStatusEnum
    severity: BugReportSeverityEnum
    created_at: datetime
    updated_on: datetime
    
    model_config = ConfigDict(from_attributes=True)


class BugReportWithUser(BugReportRead):
    """Schema for bug report with user information"""
    user_email: Optional[str] = None
    user_first_name: Optional[str] = None
    user_last_name: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)

