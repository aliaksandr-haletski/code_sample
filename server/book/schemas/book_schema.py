from pydantic import BaseModel, ConfigDict, field_validator
from typing import Optional, TYPE_CHECKING, Any, Union, List
from datetime import datetime
from server.book.enums.book_enums import CodeEnum

if TYPE_CHECKING:
    from server.book.schemas.book_schema import BookRead

class BookBase(BaseModel):
    name: str
    name_native: Optional[str] = None
    translation_id: Optional[int]
    code: Optional[str] = None  # Book code, can be string or None (values ideally from CodeEnum but not enforced)
    original_book_id: Optional[int] = None  # Reference to original book
    order: Optional[int] = None  # Order for sorting books
    cover_image_s3_key: Optional[str] = None
    cover_image_filename: Optional[str] = None

class BookCreate(BookBase):
    pass

class BookUpdate(BookBase):
    pass

class BookRead(BookBase):
    id: int
    original_book: Optional['BookRead'] = None  # Nested original book object
    cover_url: Optional[str] = None  # Use the property from Book model

    model_config = ConfigDict(from_attributes=True)


class ChapterDetail(BaseModel):
    """Chapter detail with verse count"""
    id: int
    order: int
    verses_count: int

    model_config = ConfigDict(from_attributes=True)


class BookStatsResponse(BookRead):
    """Book statistics response with chapter and verse counts"""
    chapters: int  # Number of chapters in the book
    verses: int  # Total number of verses in all chapters
    chapters_details: List['ChapterDetail']  # Details for each chapter with verse counts

    model_config = ConfigDict(from_attributes=True)


# ReadingProgress schemas
class ReadingProgressBase(BaseModel):
    book_id: int  # Required field - book being read
    last_read_chapter_id: Optional[int] = None  # Last chapter where user stopped reading
    last_read_verse_id: Optional[int] = None  # Last verse where user stopped reading
    is_completed: bool = False  # Whether the book is completed
    read_at: Optional[datetime] = None  # When the progress was last updated
    notes: Optional[str] = None  # Optional notes


class ReadingProgressCreate(ReadingProgressBase):
    @field_validator('book_id')
    @classmethod
    def validate_book_id_consistency(cls, v, info):
        """Validate that book_id is consistent with chapter.book_id if last_read_chapter_id is provided"""
        if info.data.get('last_read_chapter_id') and v:
            # This validation will be done in the service layer
            # since we need database access to check chapter.book_id
            pass
        return v


class ReadingProgressUpdate(BaseModel):
    """Schema for partial updates - all fields are optional"""
    book_id: Optional[int] = None
    last_read_chapter_id: Optional[int] = None
    last_read_verse_id: Optional[int] = None
    is_completed: Optional[bool] = None
    read_at: Optional[datetime] = None
    notes: Optional[str] = None


class ReadingProgressRead(ReadingProgressBase):
    id: int
    user_id: int
    created_at: datetime
    updated_on: datetime
    chapters_read_percentage: float = 0.0  # Percentage of chapters read based on ChapterProgress
    chapters_read_count: int = 0  # Number of chapters read
    chapters_total_count: int = 0  # Total number of chapters in the book
    
    # Exclude nested objects to avoid serialization issues
    # book: Optional[Any] = None
    # chapter: Optional[Any] = None
    # verse: Optional[Any] = None

    model_config = ConfigDict(from_attributes=True)


# ChapterProgress schemas
class ChapterProgressBase(BaseModel):
    book_id: int
    chapter_id: int
    is_read: bool = False
    read_at: Optional[datetime] = None


class ChapterProgressCreate(ChapterProgressBase):
    pass


class ChapterProgressUpdate(BaseModel):
    """Schema for partial updates - all fields are optional"""
    is_read: Optional[bool] = None
    read_at: Optional[datetime] = None


class ChapterProgressRead(ChapterProgressBase):
    id: int
    user_id: int
    created_at: datetime
    updated_on: datetime

    model_config = ConfigDict(from_attributes=True)


class UniqueBookItem(BaseModel):
    """Schema for unique book items in canonical order"""
    code: str
    name: str
    
    model_config = ConfigDict(from_attributes=True)
