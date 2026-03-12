import logging
from enum import Enum
from server.book.models.book import Book, Chapter, Verse
from server.book.schemas.book_schema import ChapterDetail
from sqlalchemy.ext.asyncio import AsyncSession
from server.book.schemas.book_schema import BookCreate, BookUpdate, UniqueBookItem
from typing import Optional, Sequence
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from sqlalchemy import func, distinct

logger = logging.getLogger()


class BookService:
    @staticmethod
    async def get(db: AsyncSession, book_id: int) -> Optional[Book]:
        result = await db.execute(
            select(Book)
            .options(selectinload(Book.original_book))
            .where(Book.id == book_id)
        )
        return result.scalars().first()

    @staticmethod
    async def get_multi(db: AsyncSession, code: Optional[str] = None, translation_id: Optional[int] = None, original_book_id: Optional[int] = None, ids: Optional[list] = None, sort_by: str = "order", sort_order: str = "asc") -> Sequence[Book]:
        # Filter by code if provided (case-insensitive)
        query = select(Book).options(selectinload(Book.original_book))
        if code:
            query = query.where(Book.code == code.lower())
        if translation_id is not None:
            query = query.where(Book.translation_id == translation_id)
        if original_book_id is not None:
            query = query.where(Book.original_book_id == original_book_id)
        if ids is not None:
            query = query.where(Book.id.in_(ids))
        
        # Apply sorting
        if sort_by == "order":
            if sort_order == "asc":
                query = query.order_by(Book.order.asc().nullslast())
            else:
                query = query.order_by(Book.order.desc().nullslast())
        elif sort_by == "name":
            if sort_order == "asc":
                query = query.order_by(Book.name.asc())
            else:
                query = query.order_by(Book.name.desc())
        elif sort_by == "code":
            if sort_order == "asc":
                query = query.order_by(Book.code.asc().nullslast())
            else:
                query = query.order_by(Book.code.desc().nullslast())
        elif sort_by == "created_at":
            if sort_order == "asc":
                query = query.order_by(Book.created_at.asc())
            else:
                query = query.order_by(Book.created_at.desc())
        
        result = await db.execute(query)
        return result.scalars().all()

    @staticmethod
    async def create(db: AsyncSession, obj_in: BookCreate) -> Book:
        data = obj_in.model_dump()
        if isinstance(data.get("code"), Enum):
            data["code"] = data["code"].value

        db_obj = Book(**data)
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    @staticmethod
    async def update(db: AsyncSession, db_obj: Book, obj_in: BookUpdate) -> Book:
        for field, value in obj_in.model_dump(exclude_unset=True).items():
            setattr(db_obj, field, value)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    @staticmethod
    async def remove(db: AsyncSession, book_id: int) -> Optional[Book]:
        result = await db.execute(select(Book).where(Book.id == book_id))
        obj = result.scalars().first()
        if obj:
            await db.delete(obj)
            await db.commit()
        return obj

    @staticmethod
    async def get_unique_books_canonical_order(db: AsyncSession) -> list[UniqueBookItem]:
        """
        Get unique books in canonical order (by code).
        Returns a list of unique book codes with their names, sorted by code.
        """
        # Get unique books with their codes and names, ordered by code
        query = select(
            Book.code,
            Book.name
        ).where(
            Book.code.isnot(None)  # Only books with codes
        ).distinct(
            Book.code
        ).order_by(
            Book.code
        )
        
        result = await db.execute(query)
        books_data = result.fetchall()
        
        # Convert to UniqueBookItem objects
        unique_books = []
        for code, name in books_data:
            unique_books.append(UniqueBookItem(
                code=code,
                name=name
            ))
        
        return unique_books

    @staticmethod
    async def get_book_stats(db: AsyncSession, book_id: int) -> Optional[dict]:
        """
        Get book statistics including chapter and verse counts.
        
        Args:
            db: Database session
            book_id: Book ID
            
        Returns:
            Dictionary with book details and statistics, or None if book not found
        """
        # Get book with original_book relationship
        result = await db.execute(
            select(Book)
            .options(selectinload(Book.original_book))
            .where(Book.id == book_id)
        )
        book = result.scalars().first()
        
        if not book:
            return None
        
        # Count chapters
        chapters_result = await db.execute(
            select(func.count(Chapter.id))
            .where(Chapter.book_id == book_id)
        )
        chapters_count = chapters_result.scalar() or 0
        
        # Count verses
        verses_result = await db.execute(
            select(func.count(Verse.id))
            .where(Verse.book_id == book_id)
        )
        verses_count = verses_result.scalar() or 0
        
        # Get chapters with verse counts
        chapters_with_verses = await db.execute(
            select(
                Chapter.id,
                Chapter.order,
                func.count(Verse.id).label("verses_count")
            )
            .outerjoin(Verse, Chapter.id == Verse.chapter_id)
            .where(Chapter.book_id == book_id)
            .group_by(Chapter.id, Chapter.order)
            .order_by(Chapter.order)
        )
        
        chapters_details = []
        for row in chapters_with_verses:
            chapters_details.append(ChapterDetail(
                id=row.id,
                order=row.order,
                verses_count=row.verses_count or 0
            ))
        
        return {
            "book": book,
            "chapters": chapters_count,
            "verses": verses_count,
            "chapters_details": chapters_details
        }
