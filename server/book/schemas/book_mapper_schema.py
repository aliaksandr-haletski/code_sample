from pydantic import BaseModel, ConfigDict, Field
from typing import Optional


class BookMapperBase(BaseModel):
    from_book_id: Optional[int] = None
    to_book_id: Optional[int] = None


class BookMapperCreate(BookMapperBase):
    pass


class BookMapperUpdate(BookMapperBase):
    pass


class BookMapper(BookMapperBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class CreateVerseMappingsRequest(BaseModel):
    """Request schema for creating verse mappings"""
    book_mapper_id: int = Field(..., description="ID of the BookMapper record")
    chapter_number: int = Field(..., description="Chapter number to create mappings for", gt=0)


class CreateVerseMappingsResponse(BaseModel):
    """Response schema for verse mappings creation"""
    book_mapper_id: int
    chapter_number: int
    from_book_id: int
    to_book_id: int
    from_verses_count: int
    to_verses_count: int
    existing_mappings: int
    created_mappings: int
    skipped_mappings: int
    
    model_config = ConfigDict(from_attributes=True)
