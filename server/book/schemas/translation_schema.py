from pydantic import BaseModel, ConfigDict
from typing import Optional

class TranslationBase(BaseModel):
    name: str
    code: Optional[str]
    language_id: Optional[int]

class TranslationCreate(TranslationBase):
    pass

class TranslationUpdate(TranslationBase):
    pass

class TranslationRead(TranslationBase):
    id: int

    model_config = ConfigDict(from_attributes=True) 