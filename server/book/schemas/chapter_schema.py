from pydantic import BaseModel, ConfigDict
from typing import Optional

class ChapterBase(BaseModel):
    name: str
    order: int
    book_id: Optional[int]

class ChapterCreate(ChapterBase):
    pass

class ChapterUpdate(ChapterBase):
    pass

class ChapterRead(ChapterBase):
    id: int

    model_config = ConfigDict(from_attributes=True) 