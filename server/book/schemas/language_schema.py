from pydantic import BaseModel, ConfigDict
from typing import Optional


class LanguageBase(BaseModel):
    code: str
    name: str
    name_native: Optional[str] = None


class LanguageCreate(LanguageBase):
    pass


class LanguageUpdate(LanguageBase):
    pass


class LanguageRead(LanguageBase):
    id: int

    model_config = ConfigDict(from_attributes=True) 