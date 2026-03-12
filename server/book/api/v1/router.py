from fastapi import APIRouter
from server.book.api.v1.endpoints.book import router as book_router
# from server.book.api.v1.endpoints.phrase import router as phrase_router
from server.book.api.v1.endpoints.translation import router as translation_router
from server.book.api.v1.endpoints.language import router as language_router
from server.book.api.v1.endpoints.chapter import router as chapter_router
from server.book.api.v1.endpoints.verse import router as verse_router
from server.book.api.v1.endpoints.verse_mapper import router as verse_mapper_router
from server.book.api.v1.endpoints.book_mapper import router as book_mapper_router
from server.book.api.v1.endpoints.book_mark import router as bookmark_router
from server.book.api.v1.endpoints.question import router as question_router
from server.book.api.v1.endpoints.message import router as message_router
from server.book.api.v1.endpoints.homework import router as homework_router
from server.book.api.v1.endpoints.homework_files import router as homework_files_router
from server.book.api.v1.endpoints.message_files import router as message_files_router
from server.book.api.v1.endpoints.reading_progress import router as reading_progress_router
from server.book.api.v1.endpoints.chapter_progress import router as chapter_progress_router
from server.book.api.v1.endpoints.book_covers import router as book_covers_router


router_v1 = APIRouter(prefix="/v1")
router_v1.include_router(translation_router, prefix="/translations", tags=["Translations"])
router_v1.include_router(language_router, prefix="/languages", tags=["Languages"])
router_v1.include_router(book_router, prefix="/books", tags=["Books"])
router_v1.include_router(chapter_router, prefix="/chapters", tags=["Chapters"])
router_v1.include_router(verse_router, prefix="/verses", tags=["Verses"])
router_v1.include_router(verse_mapper_router, prefix="/verse-mappers", tags=["Verse Mappers"])
router_v1.include_router(book_mapper_router, prefix="/book-mappers", tags=["Book Mappers"])
router_v1.include_router(bookmark_router, prefix="/book-marks", tags=["Book Marks"])
router_v1.include_router(question_router, prefix="/questions", tags=["Questions"])
router_v1.include_router(message_router, prefix="/messages", tags=["Messages"])
router_v1.include_router(message_files_router, prefix="/message-files", tags=["Message Files"])
router_v1.include_router(homework_router, prefix="/homework", tags=["Homework"])
router_v1.include_router(homework_files_router, prefix="/homework-files", tags=["Homework Files"])
router_v1.include_router(reading_progress_router, prefix="/reading-progress", tags=["Reading Progress"])
router_v1.include_router(chapter_progress_router, prefix="/chapter-progress", tags=["Chapter Progress"])
router_v1.include_router(book_covers_router, prefix="/book-covers", tags=["Book Covers"])
# router_v1.include_router(phrase_router)
