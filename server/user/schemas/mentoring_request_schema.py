import re
from pydantic import BaseModel, ConfigDict, field_validator
from typing import Optional, TYPE_CHECKING
from datetime import datetime
from uuid import UUID

from server.user.enums.user_enums import MentoringRequestStatusEnum

if TYPE_CHECKING:
    from server.user.schemas.mentoring_request_schema import MentoringRequestRead


class MentoringRequestBase(BaseModel):
    user_id: Optional[int] = None
    title: Optional[str] = None
    description: Optional[str] = None
    church_link: Optional[str] = None
    biography: Optional[str] = None
    status: Optional[str] = MentoringRequestStatusEnum.pending.value
    admin_notes: Optional[str] = None


class MentoringRequestCreate(MentoringRequestBase):
    title: Optional[str] = None
    description: Optional[str] = None
    biography: str
    
    @field_validator("description")
    @classmethod
    def validate_description(cls, value):
        """Validate description contains only English letters and allowed symbols"""
        if value is not None:
            # Check if description contains only English letters, numbers, spaces, and common punctuation
            if not re.match(r"^[A-Za-z0-9\s.,!?;:'\"()\-_@#$%&*+=<>/\\[\]{}|~`]*$", value, re.ASCII):
                raise ValueError("Description can only contain English letters, numbers, spaces, and common punctuation marks")
        return value


class MentoringRequestUpdate(MentoringRequestBase):
    @field_validator("description")
    @classmethod
    def validate_description(cls, value):
        """Validate description contains only English letters and allowed symbols"""
        if value is not None:
            # Check if description contains only English letters, numbers, spaces, and common punctuation
            if not re.match(r"^[A-Za-z0-9\s.,!?;:'\"()\-_@#$%&*+=<>/\\[\]{}|~`]*$", value, re.ASCII):
                raise ValueError("Description can only contain English letters, numbers, spaces, and common punctuation marks")
        return value


class MentoringRequestRead(MentoringRequestBase):
    id: int
    uid: UUID
    created_at: datetime
    updated_on: datetime

    model_config = ConfigDict(from_attributes=True)
