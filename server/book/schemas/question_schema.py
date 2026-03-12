from pydantic import BaseModel, ConfigDict, field_validator
from typing import Optional, TYPE_CHECKING
from datetime import datetime
from uuid import UUID
from server.book.enums.book_enums import QuestionStatusEnum

if TYPE_CHECKING:
    from server.book.schemas.question_schema import QuestionRead

class QuestionBase(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    verse_id: Optional[int] = None
    student_id: Optional[int] = None
    mentor_id: Optional[int] = None
    status: Optional[str] = QuestionStatusEnum.in_discussion.value
    is_archived: Optional[bool] = False

    @field_validator('title')
    @classmethod
    def validate_title_length(cls, v):
        """Validate title length to match database constraint (1000 characters)"""
        if v is not None and len(v) > 1000:
            raise ValueError('Title must be 1000 characters or less')
        return v

class QuestionCreate(QuestionBase):
    pass

class QuestionUpdate(QuestionBase):
    pass

class QuestionRead(QuestionBase):
    id: int
    uid: UUID
    created_at: datetime
    unread_messages: int = 0

    model_config = ConfigDict(from_attributes=True) 