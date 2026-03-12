#!/usr/bin/env python3
"""
Utility script to create verse mapping records for a book mapper and chapter.

This script creates VerseMapper records with from_verse_id and to_verse_id
without json_mapping, serving as placeholders for future mapping data.

Usage:
    python scripts/create_verse_mappings.py <book_mapper_id> <chapter_number>
    
    book_mapper_id: ID of the BookMapper record
    chapter_number: Chapter number to create mappings for

Examples:
    python scripts/create_verse_mappings.py 1 1        # Create mappings for book mapper 1, chapter 1
    python scripts/create_verse_mappings.py 2 5        # Create mappings for book mapper 2, chapter 5
"""

import sys
import os
import asyncio
from datetime import datetime

# Add the project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from server.core.postgres.setup_db import async_session
from server.book.models.book import BookMapper, Verse, Chapter, VerseMapper, BookMark, Question, Phrase, Translation
from server.user.models.user import User
from server.book.models.homework import Homework
# from server.user.models.reading_progress import ReadingProgress, ChapterProgress


async def create_verse_mappings(book_mapper_id: int, chapter_number: int):
    """
    Create verse mapping records for a specific book mapper and chapter.
    
    Args:
        book_mapper_id: ID of the BookMapper record
        chapter_number: Chapter number to create mappings for
        
    Returns:
        dict: Summary of created mappings
    """
    async with async_session() as session:
        # Get the book mapper
        book_mapper_query = select(BookMapper).where(BookMapper.id == book_mapper_id)
        book_mapper_result = await session.execute(book_mapper_query)
        book_mapper = book_mapper_result.scalar_one_or_none()
        
        if not book_mapper:
            raise ValueError(f"BookMapper with ID {book_mapper_id} not found")
        
        if not book_mapper.from_book_id or not book_mapper.to_book_id:
            raise ValueError(f"BookMapper {book_mapper_id} is missing from_book_id or to_book_id")
        
        print(f"📖 Book Mapper: {book_mapper.from_book_id} → {book_mapper.to_book_id}")
        
        # Get chapters for both books
        from_chapter_query = select(Chapter).where(
            and_(
                Chapter.book_id == book_mapper.from_book_id,
                Chapter.order == chapter_number
            )
        )
        from_chapter_result = await session.execute(from_chapter_query)
        from_chapter = from_chapter_result.scalar_one_or_none()
        
        to_chapter_query = select(Chapter).where(
            and_(
                Chapter.book_id == book_mapper.to_book_id,
                Chapter.order == chapter_number
            )
        )
        to_chapter_result = await session.execute(to_chapter_query)
        to_chapter = to_chapter_result.scalar_one_or_none()
        
        if not from_chapter:
            raise ValueError(f"Chapter {chapter_number} not found in from_book (ID: {book_mapper.from_book_id})")
        
        if not to_chapter:
            raise ValueError(f"Chapter {chapter_number} not found in to_book (ID: {book_mapper.to_book_id})")
        
        print(f"📑 From Chapter: {from_chapter.name} (ID: {from_chapter.id})")
        print(f"📑 To Chapter: {to_chapter.name} (ID: {to_chapter.id})")
        
        # Get all verses from both chapters
        from_verses_query = select(Verse).where(
            and_(
                Verse.chapter_id == from_chapter.id,
                Verse.book_id == book_mapper.from_book_id
            )
        ).order_by(Verse.order)
        from_verses_result = await session.execute(from_verses_query)
        from_verses = from_verses_result.scalars().all()
        
        to_verses_query = select(Verse).where(
            and_(
                Verse.chapter_id == to_chapter.id,
                Verse.book_id == book_mapper.to_book_id
            )
        ).order_by(Verse.order)
        to_verses_result = await session.execute(to_verses_query)
        to_verses = to_verses_result.scalars().all()
        
        print(f"📝 From verses count: {len(from_verses)}")
        print(f"📝 To verses count: {len(to_verses)}")
        
        if not from_verses:
            raise ValueError(f"No verses found in from_chapter (ID: {from_chapter.id})")
        
        if not to_verses:
            raise ValueError(f"No verses found in to_chapter (ID: {to_chapter.id})")
        
        # Check for existing mappings
        existing_mappings_query = select(VerseMapper).where(
            and_(
                VerseMapper.from_verse_id.in_([v.id for v in from_verses]),
                VerseMapper.to_verse_id.in_([v.id for v in to_verses])
            )
        )
        existing_mappings_result = await session.execute(existing_mappings_query)
        existing_mappings = existing_mappings_result.scalars().all()
        
        existing_count = len(existing_mappings)
        print(f"🔄 Existing mappings: {existing_count}")
        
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
            existing_mapping_result = await session.execute(existing_mapping_query)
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
            session.add(verse_mapping)
            created_count += 1
        
        # Commit all changes
        await session.commit()
        
        return {
            "book_mapper_id": book_mapper_id,
            "chapter_number": chapter_number,
            "from_book_id": book_mapper.from_book_id,
            "to_book_id": book_mapper.to_book_id,
            "from_verses_count": len(from_verses),
            "to_verses_count": len(to_verses),
            "existing_mappings": existing_count,
            "created_mappings": created_count,
            "skipped_mappings": skipped_count
        }


def main():
    """Main function to run the verse mapping creation."""
    
    # Parse command line arguments
    if len(sys.argv) != 3:
        print("Usage: python scripts/create_verse_mappings.py <book_mapper_id> <chapter_number>")
        print("Example: python scripts/create_verse_mappings.py 1 1")
        sys.exit(1)
    
    try:
        book_mapper_id = int(sys.argv[1])
        chapter_number = int(sys.argv[2])
    except ValueError:
        print("Error: book_mapper_id and chapter_number must be integers")
        sys.exit(1)
    
    if book_mapper_id <= 0:
        print("Error: book_mapper_id must be a positive integer")
        sys.exit(1)
    
    if chapter_number <= 0:
        print("Error: chapter_number must be a positive integer")
        sys.exit(1)
    
    print(f"🚀 Creating verse mappings for BookMapper ID: {book_mapper_id}, Chapter: {chapter_number}")
    print(f"⏰ Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("-" * 60)
    
    try:
        # Run the async function
        result = asyncio.run(create_verse_mappings(book_mapper_id, chapter_number))
        
        print("-" * 60)
        print("✅ Verse mappings created successfully!")
        print(f"📊 Summary:")
        print(f"   • Book Mapper ID: {result['book_mapper_id']}")
        print(f"   • Chapter Number: {result['chapter_number']}")
        print(f"   • From Book ID: {result['from_book_id']}")
        print(f"   • To Book ID: {result['to_book_id']}")
        print(f"   • From Verses: {result['from_verses_count']}")
        print(f"   • To Verses: {result['to_verses_count']}")
        print(f"   • Existing Mappings: {result['existing_mappings']}")
        print(f"   • Created Mappings: {result['created_mappings']}")
        print(f"   • Skipped Mappings: {result['skipped_mappings']}")
        print(f"⏰ Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
