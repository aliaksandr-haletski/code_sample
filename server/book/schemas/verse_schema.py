from pydantic import BaseModel, ConfigDict
from typing import Optional, Dict

class VerseBase(BaseModel):
    name: str
    number: Optional[int]
    order: int
    text: Optional[str]
    json_data: Optional[Dict] = None
    book_id: Optional[int]
    chapter_id: Optional[int]

class VerseCreate(VerseBase):
    pass

class VerseUpdate(VerseBase):
    pass

class VerseRead(VerseBase):
    id: int

    model_config = ConfigDict(from_attributes=True)

class VerseMapperBase(BaseModel):
    from_verse_id: Optional[int] = None  # Source verse id
    to_verse_id: Optional[int] = None    # Target verse id
    json_mapping: Optional[Dict] = None  # Mapping data

class VerseMapperCreate(VerseMapperBase):
    pass

class VerseMapperUpdate(VerseMapperBase):
    pass

class VerseMapperRead(VerseMapperBase):
    id: int
    model_config = ConfigDict(from_attributes=True) 