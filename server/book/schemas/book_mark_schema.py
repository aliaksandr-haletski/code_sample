from pydantic import BaseModel, ConfigDict
from typing import Optional
from uuid import UUID
from datetime import datetime


class BookMarkBase(BaseModel):
    user_id: Optional[int] = None
    book_id: Optional[int] = None
    chapter_id: Optional[int] = None
    verse_id: Optional[int] = None
    start: Optional[int] = None
    end: Optional[int] = None
    text: str


class BookMarkCreate(BookMarkBase):
    pass


class BookMarkUpdate(BookMarkBase):
    pass


class BookMarkRead(BookMarkBase):
    id: int
    uid: Optional[UUID] = None
    created_at: Optional[datetime] = None
    updated_on: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
