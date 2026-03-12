from datetime import timezone
from sqladmin import BaseView, expose
from starlette.requests import Request
from starlette.responses import JSONResponse
from server.book.models.book import Book, Chapter, Translation, Verse, VerseMapper, BookMapper, Question, Message, Language
from server.core.postgres.setup_db import async_session
from server.core.celery.tasks import generate_all_verse_mappings
from sqlalchemy import select, func, and_, Text
from sqlalchemy.orm import aliased
from datetime import datetime, timedelta, date


class DashboardContentAnalyticsView(BaseView):
    name = "Content Analytics"
    icon = "fa-solid fa-book"

    @expose("/dashboard/content-analytics", methods=["GET"])
    async def content_analytics(self, request: Request):
        """Content analytics subpage"""
        
        async with async_session() as session:
            # Basic content counts
            books_count = await session.scalar(select(func.count(Book.id)))
            chapters_count = await session.scalar(select(func.count(Chapter.id)))
            translations_count = await session.scalar(select(func.count(Translation.id)))
            verses_count = await session.scalar(select(func.count(Verse.id)))
            verse_mappers_count = await session.scalar(select(func.count(VerseMapper.id)))
            book_mappers_count = await session.scalar(select(func.count(BookMapper.id)))
            questions_count = await session.scalar(select(func.count(Question.id)))
            messages_count = await session.scalar(select(func.count(Message.id)))
            
            # Content creation trends (last 30 days)
            content_labels = []
            books_created = []
            chapters_created = []
            verses_created = []
            questions_created = []
            messages_created = []
            
            date_cursor = datetime.now(timezone.utc).date() - timedelta(days=29)
            for _ in range(30):
                books_count_daily = await session.scalar(
                    select(func.count(Book.id)).where(
                        func.date(Book.created_at) == date_cursor
                    )
                )
                chapters_count_daily = await session.scalar(
                    select(func.count(Chapter.id)).where(
                        func.date(Chapter.created_at) == date_cursor
                    )
                )
                verses_count_daily = await session.scalar(
                    select(func.count(Verse.id)).where(
                        func.date(Verse.created_at) == date_cursor
                    )
                )
                questions_count_daily = await session.scalar(
                    select(func.count(Question.id)).where(
                        func.date(Question.created_at) == date_cursor
                    )
                )
                messages_count_daily = await session.scalar(
                    select(func.count(Message.id)).where(
                        func.date(Message.created_at) == date_cursor
                    )
                )
                
                content_labels.append(date_cursor.strftime("%m/%d"))
                books_created.append(books_count_daily or 0)
                chapters_created.append(chapters_count_daily or 0)
                verses_created.append(verses_count_daily or 0)
                questions_created.append(questions_count_daily or 0)
                messages_created.append(messages_count_daily or 0)
                
                date_cursor += timedelta(days=1)
            
            # Translation distribution
            translation_stats = await session.execute(
                select(Language.name, func.count(Translation.id))
                .join(Translation, Language.id == Translation.language_id)
                .group_by(Language.name)
                .order_by(func.count(Translation.id).desc())
            )
            translation_languages = []
            translation_counts = []
            
            for lang, count in translation_stats:
                translation_languages.append(lang)
                translation_counts.append(count)
            
            # Book mapping statistics - percentage of mapped verses per book pair
            # First get all book mappers with book names and codes
            FromBook = aliased(Book)
            ToBook = aliased(Book)
            FromTranslation = aliased(Translation)
            ToTranslation = aliased(Translation)
            FromLanguage = aliased(Language)
            ToLanguage = aliased(Language)
            
            book_mappers = await session.execute(
                select(
                    BookMapper.id,
                    BookMapper.from_book_id,
                    BookMapper.to_book_id,
                    FromBook.name.label('from_book_name'),
                    FromBook.code.label('from_book_code'),
                    FromTranslation.code.label('from_translation_code'),
                    FromLanguage.code.label('from_language_code'),
                    ToBook.name.label('to_book_name'),
                    ToBook.code.label('to_book_code'),
                    ToTranslation.code.label('to_translation_code'),
                    ToLanguage.code.label('to_language_code')
                )
                .join(FromBook, BookMapper.from_book_id == FromBook.id)
                .join(ToBook, BookMapper.to_book_id == ToBook.id)
                .join(FromTranslation, FromBook.translation_id == FromTranslation.id)
                .join(ToTranslation, ToBook.translation_id == ToTranslation.id)
                .join(FromLanguage, FromTranslation.language_id == FromLanguage.id)
                .join(ToLanguage, ToTranslation.language_id == ToLanguage.id)
            )
            
            book_mapping_data = []
            for mapper in book_mappers:
                # Create aliases for from_verse and to_verse
                FromVerse = aliased(Verse)
                ToVerse = aliased(Verse)
                
                # Get total verses in from_book
                total_verses = await session.scalar(
                    select(func.count(Verse.id)).where(Verse.book_id == mapper.from_book_id)
                ) or 0
                
                # Get total VerseMapper records for this book pair
                total_verse_mappers = await session.scalar(
                    select(func.count(VerseMapper.id))
                    .join(FromVerse, VerseMapper.from_verse_id == FromVerse.id)
                    .join(ToVerse, VerseMapper.to_verse_id == ToVerse.id)
                    .where(and_(
                        FromVerse.book_id == mapper.from_book_id,
                        ToVerse.book_id == mapper.to_book_id
                    ))
                ) or 0
                
                # Get VerseMapper records with json_mapping filled (not NULL and not empty)
                # Using PostgreSQL-specific check: json_mapping IS NOT NULL AND json_mapping::text != 'null'
                filled_verse_mappers = await session.scalar(
                    select(func.count(VerseMapper.id))
                    .join(FromVerse, VerseMapper.from_verse_id == FromVerse.id)
                    .join(ToVerse, VerseMapper.to_verse_id == ToVerse.id)
                    .where(and_(
                        FromVerse.book_id == mapper.from_book_id,
                        ToVerse.book_id == mapper.to_book_id,
                        VerseMapper.json_mapping.isnot(None),
                        func.cast(VerseMapper.json_mapping, Text) != 'null',
                        func.cast(VerseMapper.json_mapping, Text) != '{}'
                    ))
                ) or 0
                
                # Get mapped verses (count distinct from_verse_id with json_mapping)
                mapped_verses = await session.scalar(
                    select(func.count(func.distinct(VerseMapper.from_verse_id)))
                    .join(FromVerse, VerseMapper.from_verse_id == FromVerse.id)
                    .join(ToVerse, VerseMapper.to_verse_id == ToVerse.id)
                    .where(and_(
                        FromVerse.book_id == mapper.from_book_id,
                        ToVerse.book_id == mapper.to_book_id,
                        VerseMapper.json_mapping.isnot(None),
                        func.cast(VerseMapper.json_mapping, Text) != 'null',
                        func.cast(VerseMapper.json_mapping, Text) != '{}'
                    ))
                ) or 0
                
                mapping_percentage = (mapped_verses / total_verses * 100) if total_verses > 0 else 0
                
                # Format book display names with code, translation and language
                from_book_display = f"{mapper.from_book_name}"
                if mapper.from_book_code:
                    from_book_display += f" ({mapper.from_book_code})"
                if mapper.from_translation_code or mapper.from_language_code:
                    codes = []
                    if mapper.from_translation_code:
                        codes.append(mapper.from_translation_code)
                    if mapper.from_language_code:
                        codes.append(mapper.from_language_code)
                    from_book_display += f" [{' / '.join(codes)}]"
                
                to_book_display = f"{mapper.to_book_name}"
                if mapper.to_book_code:
                    to_book_display += f" ({mapper.to_book_code})"
                if mapper.to_translation_code or mapper.to_language_code:
                    codes = []
                    if mapper.to_translation_code:
                        codes.append(mapper.to_translation_code)
                    if mapper.to_language_code:
                        codes.append(mapper.to_language_code)
                    to_book_display += f" [{' / '.join(codes)}]"
                
                book_mapping_data.append({
                    'book_mapper_id': mapper.id,
                    'from_book_name': from_book_display,
                    'to_book_name': to_book_display,
                    'mapped_verses': mapped_verses,
                    'total_verses': total_verses,
                    'total_verse_mappers': total_verse_mappers,
                    'filled_verse_mappers': filled_verse_mappers,
                    'mapping_percentage': round(mapping_percentage, 2)
                })
        
        context = {
            "request": request,
            "books_count": books_count or 0,
            "chapters_count": chapters_count or 0,
            "translations_count": translations_count or 0,
            "verses_count": verses_count or 0,
            "verse_mappers_count": verse_mappers_count or 0,
            "book_mappers_count": book_mappers_count or 0,
            "questions_count": questions_count or 0,
            "messages_count": messages_count or 0,
            "content_labels": content_labels,
            "books_created": books_created,
            "chapters_created": chapters_created,
            "verses_created": verses_created,
            "questions_created": questions_created,
            "messages_created": messages_created,
            "translation_languages": translation_languages,
            "translation_counts": translation_counts,
            "book_mapping_data": book_mapping_data,
        }
        
        return await self.templates.TemplateResponse(request, "sqladmin/content_analytics.html", context)

    @expose("/dashboard/content-analytics/generate-verse-mappings", methods=["POST"])
    async def generate_verse_mappings_for_book_mapper(self, request: Request):
        """Generate verse mappings for a specific book mapper"""
        try:
            # Get book_mapper_id from request body
            data = await request.json()
            book_mapper_id = data.get("book_mapper_id")
            
            if not book_mapper_id:
                return JSONResponse({
                    "success": False,
                    "message": "book_mapper_id is required"
                }, status_code=400)
            
            # Start the background task
            task = generate_all_verse_mappings.delay(int(book_mapper_id))
            
            return JSONResponse({
                "success": True,
                "message": f"Verse mappings generation started for BookMapper #{book_mapper_id}",
                "task_id": task.id,
                "book_mapper_id": book_mapper_id
            })
        except Exception as e:
            return JSONResponse({
                "success": False,
                "message": f"Error starting verse mappings generation: {str(e)}"
            }, status_code=500)

