from pydantic import BaseModel, ConfigDict, field_validator, computed_field
from typing import Optional, List, TYPE_CHECKING, Any
from datetime import datetime
from uuid import UUID

from server.book.enums.book_enums import HomeworkStatusEnum

if TYPE_CHECKING:
    from server.book.schemas.homework_schema import HomeworkRead


class HomeworkBase(BaseModel):
    title: str
    description: Optional[str] = None
    due_date: Optional[datetime] = None
    book_id: Optional[int] = None
    student_id: Optional[int] = None
    mentor_id: Optional[int] = None
    status: Optional[HomeworkStatusEnum] = HomeworkStatusEnum.assigned
    completed_at: Optional[datetime] = None
    is_archived: Optional[bool] = False

    @field_validator('title')
    @classmethod
    def validate_title_length(cls, v):
        """Validate title length to match database constraint (200 characters)"""
        if v is not None and len(v) > 200:
            raise ValueError('Title must be 200 characters or less')
        return v

    @field_validator('due_date')
    @classmethod
    def validate_due_date(cls, v):
        """Convert timezone-aware datetime to timezone-naive for database storage"""
        if v is not None and v.tzinfo is not None:
            # Convert to UTC and remove timezone info
            return v.astimezone().replace(tzinfo=None)
        return v


class HomeworkCreate(HomeworkBase):
    pass


class HomeworkUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    due_date: Optional[datetime] = None
    book_id: Optional[int] = None
    student_id: Optional[int] = None
    mentor_id: Optional[int] = None
    status: Optional[HomeworkStatusEnum] = None
    completed_at: Optional[datetime] = None
    is_archived: Optional[bool] = None

    @field_validator('title')
    @classmethod
    def validate_title_length(cls, v):
        """Validate title length to match database constraint (200 characters)"""
        if v is not None and len(v) > 200:
            raise ValueError('Title must be 200 characters or less')
        return v

    @field_validator('due_date')
    @classmethod
    def validate_due_date(cls, v):
        """Convert timezone-aware datetime to timezone-naive for database storage"""
        if v is not None and v.tzinfo is not None:
            # Convert to UTC and remove timezone info
            return v.astimezone().replace(tzinfo=None)
        return v


class HomeworkRead(HomeworkBase):
    id: int
    uid: UUID
    created_at: datetime
    updated_on: datetime
    unread_messages: int = 0

    model_config = ConfigDict(from_attributes=True)


class HomeworkFileBase(BaseModel):
    filename: str
    original_filename: str
    file_size: Optional[int] = None
    mime_type: Optional[str] = None
    s3_bucket: str
    s3_key: str
    s3_url: Optional[str] = None
    homework_id: int
    uploaded_by_id: Optional[int] = None
    
    @property
    def full_path(self) -> str:
        """Get full path to file in S3"""
        return f"{self.s3_bucket}/{self.s3_key}"


class HomeworkFileCreate(HomeworkFileBase):
    pass


class HomeworkFileUpdate(BaseModel):
    filename: Optional[str] = None
    original_filename: Optional[str] = None
    file_size: Optional[int] = None
    mime_type: Optional[str] = None
    s3_url: Optional[str] = None


class HomeworkFileRead(HomeworkFileBase):
    id: int
    uid: UUID
    created_at: datetime
    updated_on: datetime

    model_config = ConfigDict(from_attributes=True)


class HomeworkWithFiles(HomeworkRead):
    files: List[HomeworkFileRead] = []


class HomeworkFileUploadResponse(BaseModel):
    """Response model for file upload"""
    id: int
    uid: UUID
    filename: str
    original_filename: str
    file_size: int
    mime_type: Optional[str] = None
    s3_url: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
    
    @property
    def full_path(self) -> str:
        """Get full path to file in S3"""
        return f"{self.s3_bucket}/{self.s3_key}"


class HomeworkFileDownloadResponse(BaseModel):
    """Response model for file download"""
    download_url: str
    expires_in: int
    filename: str
    file_size: int
    mime_type: Optional[str] = None
