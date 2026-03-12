from pydantic import BaseModel, ConfigDict
from typing import Optional

class PhraseBase(BaseModel):
    order: int
    book_id: Optional[int]
    chapter_id: Optional[int]
    verse_id: Optional[int]
    text: str

class PhraseCreate(PhraseBase):
    pass

class PhraseUpdate(PhraseBase):
    pass

class PhraseRead(PhraseBase):
    id: int

    model_config = ConfigDict(from_attributes=True) 