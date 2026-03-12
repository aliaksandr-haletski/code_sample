from asgiref.sync import async_to_sync
from server.book.models.book import BookMapper, Book, Verse, Chapter, VerseMapper
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from server.book.schemas.book_mapper_schema import BookMapperCreate, BookMapperUpdate, CreateVerseMappingsResponse
from typing import List, Optional, Sequence, Dict, Any
from sqlalchemy.future import select
from sqlalchemy import and_
from fastapi import HTTPException
from server.config import settings


class BookMapperService:
    @staticmethod
    async def _validate_books_exist(db: AsyncSession, from_book_id: int, to_book_id: int) -> tuple[Book, Book]:
        """Validate that both books exist and return them"""
        from_book = await db.get(Book, from_book_id)
        to_book = await db.get(Book, to_book_id)
        
        if not from_book:
            raise HTTPException(status_code=404, detail=f"From book with id {from_book_id} not found")
        if not to_book:
            raise HTTPException(status_code=404, detail=f"To book with id {to_book_id} not found")
        
        return from_book, to_book

    @staticmethod
    async def _validate_book_codes(from_book: Book, to_book: Book, from_book_id: int, to_book_id: int) -> None:
        """Validate that books have non-empty and same codes"""
        # Check if books have empty codes
        if from_book.code is None or from_book.code == "":  # type: ignore
            raise HTTPException(
                status_code=400, 
                detail=f"From book with id {from_book_id} has empty code"
            )
        if to_book.code is None or to_book.code == "":  # type: ignore
            raise HTTPException(
                status_code=400, 
                detail=f"To book with id {to_book_id} has empty code"
            )
        
        # Check if books have different codes
        if from_book.code != to_book.code:  # type: ignore
            raise HTTPException(
                status_code=400, 
                detail=f"Cannot create mapping between books with different codes: {from_book.code} and {to_book.code}"
            )

    @staticmethod
    async def _validate_mapping_unique(
        db: AsyncSession, 
        from_book_id: int, 
        to_book_id: int, 
        exclude_id: Optional[int] = None
    ) -> None:
        """Validate that mapping between these books doesn't already exist"""
        stmt = select(BookMapper).where(
            BookMapper.from_book_id == from_book_id,
            BookMapper.to_book_id == to_book_id
        )
        if exclude_id is not None:
            stmt = stmt.where(BookMapper.id != exclude_id)
        
        existing_mapping = await db.execute(stmt)
        if existing_mapping.scalars().first():
            raise HTTPException(
                status_code=400,
                detail="Mapping between these books already exists"
            )

    @staticmethod
    async def get(db: AsyncSession, book_mapper_id: int) -> Optional[BookMapper]:
        result = await db.execute(select(BookMapper).where(BookMapper.id == book_mapper_id))
        return result.scalars().first()

    @staticmethod
    async def get_multi(
        db: AsyncSession,
        from_book_id: Optional[int] = None,
        to_book_id: Optional[int] = None
    ) -> Sequence[BookMapper]:
        stmt = select(BookMapper)
        if from_book_id is not None:
            stmt = stmt.where(BookMapper.from_book_id == from_book_id)
        if to_book_id is not None:
            stmt = stmt.where(BookMapper.to_book_id == to_book_id)
        result = await db.execute(stmt)
        return result.scalars().all()

    @staticmethod
    async def create(db: AsyncSession, obj_in: BookMapperCreate) -> BookMapper:
        # Validate books and their codes
        from_book, to_book = await BookMapperService._validate_books_exist(
            db, obj_in.from_book_id, obj_in.to_book_id  # type: ignore
        )
        await BookMapperService._validate_book_codes(
            from_book, to_book, obj_in.from_book_id, obj_in.to_book_id  # type: ignore
        )
        await BookMapperService._validate_mapping_unique(
            db, obj_in.from_book_id, obj_in.to_book_id  # type: ignore
        )
        
        db_obj = BookMapper(**obj_in.model_dump())
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    @staticmethod
    async def update(db: AsyncSession, db_obj: BookMapper, obj_in: BookMapperUpdate) -> BookMapper:
        # If updating book IDs, validate them
        if obj_in.from_book_id is not None or obj_in.to_book_id is not None:
            from_book_id = obj_in.from_book_id if obj_in.from_book_id is not None else db_obj.from_book_id
            to_book_id = obj_in.to_book_id if obj_in.to_book_id is not None else db_obj.to_book_id
            
            # Validate books and their codes
            from_book, to_book = await BookMapperService._validate_books_exist(
                db, from_book_id, to_book_id  # type: ignore
            )
            await BookMapperService._validate_book_codes(
                from_book, to_book, from_book_id, to_book_id  # type: ignore
            )
            await BookMapperService._validate_mapping_unique(
                db, from_book_id, to_book_id, exclude_id=db_obj.id  # type: ignore
            )
        
        for field, value in obj_in.model_dump(exclude_unset=True).items():
            setattr(db_obj, field, value)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    @staticmethod
    async def delete(db: AsyncSession, book_mapper_id: int) -> bool:
        obj = await db.get(BookMapper, book_mapper_id)
        if obj:
            await db.delete(obj)
            await db.commit()
            return True
        return False

    @staticmethod
    async def create_verse_mappings(
        db: AsyncSession, 
        book_mapper_id: int, 
        chapter_number: int
    ) -> CreateVerseMappingsResponse:
        """
        Create verse mapping records for a specific book mapper and chapter.
        
        Args:
            db: Database session
            book_mapper_id: ID of the BookMapper record
            chapter_number: Chapter number to create mappings for
            
        Returns:
            CreateVerseMappingsResponse: Summary of created mappings
        """
        # Get the book mapper
        book_mapper = await BookMapperService.get(db, book_mapper_id)
        if not book_mapper:
            raise HTTPException(status_code=404, detail=f"BookMapper with ID {book_mapper_id} not found")
        
        if not book_mapper.from_book_id or not book_mapper.to_book_id:
            raise HTTPException(
                status_code=400, 
                detail=f"BookMapper {book_mapper_id} is missing from_book_id or to_book_id"
            )
        
        # Get chapters for both books
        from_chapter_query = select(Chapter).where(
            and_(
                Chapter.book_id == book_mapper.from_book_id,
                Chapter.order == chapter_number
            )
        )
        from_chapter_result = await db.execute(from_chapter_query)
        from_chapter = from_chapter_result.scalar_one_or_none()
        
        to_chapter_query = select(Chapter).where(
            and_(
                Chapter.book_id == book_mapper.to_book_id,
                Chapter.order == chapter_number
            )
        )
        to_chapter_result = await db.execute(to_chapter_query)
        to_chapter = to_chapter_result.scalar_one_or_none()
        
        if not from_chapter:
            raise HTTPException(
                status_code=404, 
                detail=f"Chapter {chapter_number} not found in from_book (ID: {book_mapper.from_book_id})"
            )
        
        if not to_chapter:
            raise HTTPException(
                status_code=404, 
                detail=f"Chapter {chapter_number} not found in to_book (ID: {book_mapper.to_book_id})"
            )
        
        # Get all verses from both chapters
        from_verses_query = select(Verse).where(
            and_(
                Verse.chapter_id == from_chapter.id,
                Verse.book_id == book_mapper.from_book_id
            )
        ).order_by(Verse.order)
        from_verses_result = await db.execute(from_verses_query)
        from_verses = from_verses_result.scalars().all()
        
        to_verses_query = select(Verse).where(
            and_(
                Verse.chapter_id == to_chapter.id,
                Verse.book_id == book_mapper.to_book_id
            )
        ).order_by(Verse.order)
        to_verses_result = await db.execute(to_verses_query)
        to_verses = to_verses_result.scalars().all()
        
        if not from_verses:
            raise HTTPException(
                status_code=404, 
                detail=f"No verses found in from_chapter (ID: {from_chapter.id})"
            )
        
        if not to_verses:
            raise HTTPException(
                status_code=404, 
                detail=f"No verses found in to_chapter (ID: {to_chapter.id})"
            )
        
        # Check for existing mappings
        existing_mappings_query = select(VerseMapper).where(
            and_(
                VerseMapper.from_verse_id.in_([v.id for v in from_verses]),
                VerseMapper.to_verse_id.in_([v.id for v in to_verses])
            )
        )
        existing_mappings_result = await db.execute(existing_mappings_query)
        existing_mappings = existing_mappings_result.scalars().all()
        
        existing_count = len(existing_mappings)
        
        # Create new mappings
        created_count = 0
        skipped_count = 0
        
        # Create mappings for each verse pair (1:1 mapping by order)
        max_verses = max(len(from_verses), len(to_verses))
        
        for i in range(max_verses):
            from_verse = from_verses[i] if i < len(from_verses) else None
            to_verse = to_verses[i] if i < len(to_verses) else None
            
            if not from_verse or not to_verse:
                continue
            
            # Check if mapping already exists
            existing_mapping_query = select(VerseMapper).where(
                and_(
                    VerseMapper.from_verse_id == from_verse.id,
                    VerseMapper.to_verse_id == to_verse.id
                )
            )
            existing_mapping_result = await db.execute(existing_mapping_query)
            existing_mapping = existing_mapping_result.scalar_one_or_none()
            
            if existing_mapping:
                skipped_count += 1
                continue
            
            # Create new mapping
            verse_mapping = VerseMapper(
                from_verse_id=from_verse.id,
                to_verse_id=to_verse.id,
                json_mapping=None  # Empty as requested
            )
            db.add(verse_mapping)
            created_count += 1
        
        # Commit all changes
        await db.commit()
        
        return CreateVerseMappingsResponse(
            book_mapper_id=book_mapper_id,
            chapter_number=chapter_number,
            from_book_id=book_mapper.from_book_id,
            to_book_id=book_mapper.to_book_id,
            from_verses_count=len(from_verses),
            to_verses_count=len(to_verses),
            existing_mappings=existing_count,
            created_mappings=created_count,
            skipped_mappings=skipped_count
        )
    
    
    @staticmethod
    def generate_all_verse_mappings_sync(book_mapper_id: int) -> Dict[str, Any]:
        """
        Sync wrapper for generate_all_verse_mappings for Celery tasks.
        
        Args:
            book_mapper_id: ID of the BookMapper record
            
        Returns:
            Dict with summary of created mappings
        """
        # Create async engine and session for this call
        async_engine = create_async_engine(settings.DATABASE_URL, echo=False)
        async_session_maker = async_sessionmaker(
            async_engine,
            expire_on_commit=False,
            autoflush=True,
            autocommit=False,
        )
        
        @async_to_sync
        async def _run_async():
            async with async_session_maker() as session:
                return await BookMapperService.generate_all_verse_mappings(session, book_mapper_id)
        
        return _run_async()


    @staticmethod
    async def generate_all_verse_mappings(db: AsyncSession, book_mapper_id: int) -> Dict[str, Any]:
        """
        Generate verse mappings for all chapters in a book mapper (async version).
        
        Args:
            db: Async database session
            book_mapper_id: ID of the BookMapper record
            
        Returns:
            Dict with summary of created mappings
        """
        # Get the book mapper
        book_mapper = await BookMapperService.get(db, book_mapper_id)
        if not book_mapper:
            return {
                "success": False,
                "error": f"BookMapper with ID {book_mapper_id} not found"
            }
        
        if not book_mapper.from_book_id or not book_mapper.to_book_id:
            return {
                "success": False,
                "error": f"BookMapper {book_mapper_id} is missing from_book_id or to_book_id"
            }
        
        # Get all chapters from the from_book
        from_chapters_result = await db.execute(
            select(Chapter)
            .where(Chapter.book_id == book_mapper.from_book_id)
            .order_by(Chapter.order)
        )
        from_chapters = from_chapters_result.scalars().all()
        
        if not from_chapters:
            return {
                "success": False,
                "error": f"No chapters found for book {book_mapper.from_book_id}"
            }
        
        # Process each chapter
        total_created = 0
        total_skipped = 0
        total_chapters = len(from_chapters)
        processed_chapters = 0
        errors = []
        
        for chapter in from_chapters:
            try:
                result = await BookMapperService.create_verse_mappings(
                    db,
                    book_mapper_id,
                    chapter.order
                )
                total_created += result.created_mappings
                total_skipped += result.skipped_mappings
                processed_chapters += 1
                
                # Commit after each chapter to avoid long transactions
                await db.commit()
                
            except Exception as e:
                errors.append({
                    "chapter": chapter.order,
                    "error": str(e)
                })
                await db.rollback()
        
        return {
            "success": True,
            "book_mapper_id": book_mapper_id,
            "from_book_id": book_mapper.from_book_id,
            "to_book_id": book_mapper.to_book_id,
            "total_chapters": total_chapters,
            "processed_chapters": processed_chapters,
            "total_created": total_created,
            "total_skipped": total_skipped,
            "errors": errors
        }
