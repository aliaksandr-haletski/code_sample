from datetime import datetime
from uuid import UUID
from typing import Optional
from pydantic import BaseModel, ConfigDict


class NotificationBase(BaseModel):
    title: str
    message: str
    is_read: bool = False
    is_active: bool = True

class NotificationCreate(NotificationBase):
    homework_id: Optional[int] = None
    question_id: Optional[int] = None

class NotificationUpdate(NotificationBase):
    homework_id: Optional[int] = None
    question_id: Optional[int] = None

class NotificationRead(NotificationBase):
    id: int
    uid: UUID
    user_id: int
    homework_id: Optional[int] = None
    question_id: Optional[int] = None
    created_at: datetime
    updated_on: datetime

    model_config = ConfigDict(from_attributes=True)
