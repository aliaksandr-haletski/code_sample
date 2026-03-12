import re
from pydantic import BaseModel, ConfigDict, field_validator
from typing import Optional, TYPE_CHECKING
from datetime import datetime
from uuid import UUID

from server.user.enums.user_enums import MentorRequestStatusEnum

if TYPE_CHECKING:
    from server.user.schemas.mentor_request_schema import MentorRequestRead


class MentorRequestBase(BaseModel):
    student_id: Optional[int] = None
    mentor_id: Optional[int] = None
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = MentorRequestStatusEnum.pending.value


class MentorRequestCreate(MentorRequestBase):
    @field_validator("description")
    @classmethod
    def validate_description(cls, value):
        """Validate description contains only English letters and allowed symbols"""
        if value is not None:
            # Check if description contains only English letters, numbers, spaces, and common punctuation
            if not re.match(r"^[A-Za-z0-9\s.,!?;:'\"()\-_@#$%&*+=<>/\\[\]{}|~`]*$", value, re.ASCII):
                raise ValueError("Description can only contain English letters, numbers, spaces, and common punctuation marks")
        return value


class MentorRequestUpdate(MentorRequestBase):
    @field_validator("description")
    @classmethod
    def validate_description(cls, value):
        """Validate description contains only English letters and allowed symbols"""
        if value is not None:
            # Check if description contains only English letters, numbers, spaces, and common punctuation
            if not re.match(r"^[A-Za-z0-9\s.,!?;:'\"()\-_@#$%&*+=<>/\\[\]{}|~`]*$", value, re.ASCII):
                raise ValueError("Description can only contain English letters, numbers, spaces, and common punctuation marks")
        return value


class MentorRequestRead(MentorRequestBase):
    id: int
    uid: UUID
    created_at: datetime
    updated_on: datetime

    model_config = ConfigDict(from_attributes=True)
