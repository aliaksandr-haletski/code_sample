from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, TYPE_CHECKING, List, Union
from datetime import datetime
from uuid import UUID

if TYPE_CHECKING:
    from server.book.schemas.message_schema import MessageRead, MessageFileRead

class MessageBase(BaseModel):
    content: Optional[str] = None
    question_id: Optional[int] = None
    homework_id: Optional[int] = None
    from_user_id: Optional[int] = None
    to_user_id: Optional[int] = None
    is_read: bool = False

class MessageCreate(MessageBase):
    pass

class MessageUpdate(MessageBase):
    pass

class MessageMarkAsRead(BaseModel):
    """Schema for marking message as read"""
    is_read: bool = True

class MessageBulkMarkAsRead(BaseModel):
    """Schema for bulk marking messages as read"""
    ids: List[Union[int, UUID]] = Field(..., description="List of message IDs to mark as read")

class MessageRead(MessageBase):
    id: int
    uid: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MessageFileBase(BaseModel):
    filename: str
    original_filename: str
    file_size: Optional[int] = None
    mime_type: Optional[str] = None
    s3_bucket: str
    s3_key: str
    s3_url: Optional[str] = None
    message_id: int
    uploaded_by_id: Optional[int] = None
    
    @property
    def full_path(self) -> str:
        """Get full path to file in S3"""
        return f"{self.s3_bucket}/{self.s3_key}"


class MessageFileCreate(MessageFileBase):
    pass


class MessageFileUpdate(BaseModel):
    filename: Optional[str] = None
    original_filename: Optional[str] = None
    file_size: Optional[int] = None
    mime_type: Optional[str] = None
    s3_url: Optional[str] = None


class MessageFileRead(MessageFileBase):
    id: int
    uid: UUID
    created_at: datetime
    updated_on: datetime

    model_config = ConfigDict(from_attributes=True)


class MessageWithFiles(MessageRead):
    files: List[MessageFileRead] = []


class MessageFileUploadResponse(BaseModel):
    """Response model for message file upload"""
    id: int
    uid: UUID
    filename: str
    original_filename: str
    file_size: int
    mime_type: Optional[str] = None
    s3_url: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)