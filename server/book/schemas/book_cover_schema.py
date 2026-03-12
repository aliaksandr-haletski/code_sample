from pydantic import BaseModel, ConfigDict
from typing import Optional


class BookCoverUploadResponse(BaseModel):
    """Response schema for book cover upload"""
    s3_key: str
    filename: str
    file_size: int
    book_id: int
    
    model_config = ConfigDict(from_attributes=True)


class BookCoverUrlResponse(BaseModel):
    """Response schema for book cover URL"""
    book_id: int
    cover_url: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)
