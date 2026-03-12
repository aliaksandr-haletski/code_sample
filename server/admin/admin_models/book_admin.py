from sqladmin import ModelView, action
from starlette.requests import Request
from starlette.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import UploadFile
from markupsafe import Markup
import logging

from server.book.models.book import Book
from server.book.services.book_cover_service import BookCoverService
from server.core.postgres.setup_db import get_session

logger = logging.getLogger(__name__)


class BookAdmin(ModelView, model=Book):
    name = "Book"
    name_plural = "Books"
    icon = "fa-solid fa-book"

    can_create = True
    can_edit = True
    can_delete = True

    column_list = [
        "id",
        "cover_url",
        "name",
        "name_native",
        "code",
        "translation",
        "original_book",
        "created_at",
    ]
    
    column_details_list = [
        "id",
        "name",
        "name_native",
        "code",
        "order",
        "translation_id",
        "original_book_id",
        "cover_image_filename",
        "cover_image_s3_key",
        "created_at",
        "updated_on",
    ]
    
    column_searchable_list = [
        "id",
        "name",
        "name_native",
        "code",
        "created_at",
    ]

    form_excluded_columns = ["verses", "chapters", "phrases", "cover_image_s3_key"]  # Exclude relations and S3 key from form

    # Configure AJAX refs for form fields to enable search by name
    form_ajax_refs = {
        "original_book": {
            "fields": ["id", "name", "name_native", "code"],
            "page_size": 20,
        },
    }

    # Custom formatters
    def format_cover_url(model, attribute: str) -> str:
        """Format cover URL with preview image for list view"""
        cover_url = getattr(model, attribute, None)
        
        if not cover_url or cover_url == "No cover" or cover_url.startswith("Error:"):
            return Markup('<span style="color: #6c757d;">No cover</span>')
        
        html = f"""
        <div style="text-align: center;">
            <img src="{cover_url}" 
                 style="max-width: 50px; max-height: 50px; border-radius: 4px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);"
                 onerror="this.style.display='none'; this.nextElementSibling.style.display='inline';">
            <span style="display: none; color: #6c757d; font-size: 12px;">Image failed to load</span>
        </div>
        """
        return Markup(html)

    def format_cover_image_filename(model, attribute: str) -> str:
        """Format cover image filename with action buttons"""
        filename = getattr(model, attribute, None) or "No cover uploaded"
        
        html = f"""
        <div>
            <div style="margin-bottom: 10px;">
                <strong>File:</strong> {filename}
            </div>
            <div style="margin-top: 10px;">
                <a href="/api/admin/book-covers/{model.id}/upload" 
                   style="background: #007bff; color: white; padding: 6px 12px; text-decoration: none; border-radius: 3px; font-size: 12px; margin-right: 5px; display: inline-block;">
                   📁 Upload
                </a>
                <a href="/api/admin/book-covers/{model.id}/delete" 
                   onclick="return confirm('Delete cover?')"
                   style="background: #dc3545; color: white; padding: 6px 12px; text-decoration: none; border-radius: 3px; font-size: 12px; display: inline-block;">
                   🗑️ Delete
                </a>
            </div>
        </div>
        """
        return Markup(html)
    
    column_formatters = {
        "cover_url": format_cover_url,
    }
    
    column_details_formatters = {
        Book.cover_image_filename: format_cover_image_filename,
    }

    def is_visible(self, request: Request) -> bool:
        return True

    def is_accessible(self, request: Request) -> bool:
        return True

    @action(
        name="upload_cover",
        label="UplC",
        add_in_detail=True,
        add_in_list=False,
    )
    async def upload_cover(self, request: Request) -> RedirectResponse:
        """Action to upload cover"""
        pks = request.query_params.get("pks", "").split(",")
        if pks:
            book_id = pks[0]  # Take first selected book
            return RedirectResponse(url=f"/api/admin/book-covers/{book_id}/upload", status_code=302)
        
        referer = request.headers.get("Referer")
        if referer:
            return RedirectResponse(referer)
        else:
            return RedirectResponse(request.url_for("admin:list", identity=self.identity))

    @action(
        name="delete_cover",
        label="DelC",
        confirmation_message="Are you sure you want to delete the cover?",
        add_in_detail=True,
        add_in_list=False,
    )
    async def delete_cover(self, request: Request) -> RedirectResponse:
        """Action to delete cover - perform deletion directly"""
        pks = request.query_params.get("pks", "").split(",")
        if not pks or not pks[0]:
            referer = request.headers.get("Referer")
            if referer:
                return RedirectResponse(referer)
            else:
                return RedirectResponse(request.url_for("admin:list", identity=self.identity))
        
        book_id = int(pks[0])
        
        try:
            # Use async session for database operations
            from server.core.postgres.setup_db import async_session
            async with async_session() as session:
                # Get the book model
                book = await session.get(Book, book_id)
                if not book:
                    logger.error(f"Book {book_id} not found")
                    referer = request.headers.get("Referer")
                    if referer:
                        return RedirectResponse(referer)
                    else:
                        return RedirectResponse(request.url_for("admin:list", identity=self.identity))
                
                # Delete cover using service
                cover_service = BookCoverService()
                success = await cover_service.delete_book_cover(session, book_id)
                
                if success:
                    logger.info(f"Cover deleted successfully for book {book_id}")
                else:
                    logger.error(f"Failed to delete cover for book {book_id}")
            
        except Exception as e:
            logger.error(f"Error deleting cover for book {book_id}: {e}")
        
        # Redirect back to the same page
        referer = request.headers.get("Referer")
        if referer:
            return RedirectResponse(referer)
        else:
            return RedirectResponse(request.url_for("admin:list", identity=self.identity))


