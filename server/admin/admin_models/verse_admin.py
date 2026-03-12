import json
from sqladmin import ModelView, action
from sqladmin.filters import ForeignKeyFilter
from starlette.requests import Request
from starlette.responses import RedirectResponse
from server.core.celery.tasks import enhance_verse_with_strongs_task

from server.book.models.book import Verse, Book, Chapter


class VerseAdmin(ModelView, model=Verse):
    name = "Verse"
    name_plural = "Verses"
    icon = "fa-solid fa-paragraph"

    can_create = True
    can_edit = True
    can_delete = True

    column_list = [
        Verse.id,
        "book",
        Verse.name,
        Verse.order,
        "chapter",
        "has_strong_id",
        Verse.text,
        Verse.json_data,

        Verse.created_at,
    ]
    column_searchable_list = [
        Verse.id,
        Verse.name,
        Verse.text,
        Verse.created_at,
    ]
    
    # Add filters for better data exploration
    column_filters = [
        ForeignKeyFilter(
            Verse.book_id,
            foreign_display_field="name",
            foreign_model=Book,
            title="Book"
        ),
        ForeignKeyFilter(
            Verse.chapter_id,
            foreign_display_field="name",
            foreign_model=Chapter,
            title="Chapter"
        ),
    ]
    
    # Enable filters in the UI
    can_filter = True
    
    # Custom formatters for better display
    column_formatters = {
        Verse.text: lambda m, a: VerseAdmin._format_text_static(m.text),
        Verse.json_data: lambda m, a: VerseAdmin._format_json_data_static(m.json_data),
        "has_strong_id": lambda m, a: VerseAdmin._format_has_strong_id(m),
        "book": lambda m, a: VerseAdmin._format_book_static(m.book),
    }
    
    # Column details for editing
    column_details_list = [
        Verse.id,
        "book",
        Verse.name,
        Verse.number,
        Verse.order,
        "chapter",
        "has_strong_id",
        Verse.text,
        Verse.json_data,
        Verse.created_at,
        Verse.updated_on,
    ]

    @staticmethod
    def _format_text_static(text):
        """
        Format text for display in the admin interface (truncate to 60 characters)
        """
        if not text:
            return "No text"
        
        text_str = str(text)
        if len(text_str) > 60:
            return text_str[:60] + "..."
        return text_str
    
    @staticmethod
    def _format_book_static(book):
        """
        Format book for display in the admin interface (truncate to 40 characters)
        """
        if not book:
            return "No book"
        
        # Get book name, prefer name over string representation
        book_str = str(book)
        if len(book_str) > 25:
            return book_str[:25] + "..."
        return book_str
    
    @staticmethod
    def _format_json_data_static(json_data):
        """
        Format JSON data for display in the admin interface
        """
        if not json_data:
            return "No data"
        
        try:
            # Pretty format JSON with indentation
            formatted_json = json.dumps(json_data, indent=2, ensure_ascii=False)
            
            # Truncate if too long for table view
            if len(formatted_json) > 60:
                formatted_json = formatted_json[:60] + "..."
            
            return formatted_json
        except (TypeError, ValueError):
            return str(json_data)
    
    @staticmethod
    def _format_has_strong_id(verse):
        """
        Format has_strong_id property for display in the admin interface
        """
        try:
            has_strong = verse.has_strong_id
            return "✓ Yes" if has_strong else "✗ No"
        except Exception:
            return "Error"
    
    def _format_json_data(self, json_data):
        """
        Format JSON data for display in the admin interface
        """
        return self._format_json_data_static(json_data)

    def is_visible(self, request: Request) -> bool:
        return True

    def is_accessible(self, request: Request) -> bool:
        return True

    @action(
        name="enhance_with_strongs",
        label="Enhance with Strong's Numbers",
        confirmation_message="Are you sure you want to enhance this verse with Strong's numbers? This will use OpenAI API to analyze the verse and add Strong's numbers to words that have them."
    )
    async def enhance_with_strongs(self, request: Request):
        """
        Action to enhance a verse with Strong's numbers using OpenAI API
        """
        # Get the verse ID from query parameters (SQLAdmin passes pks parameter)
        pks = request.query_params.get("pks")
        if not pks:
            return RedirectResponse(
                url=request.url_for("admin:list", identity="verse"),
                status_code=400
            )
        
        try:
            # pks can be comma-separated, but we'll take the first one
            verse_id = int(pks.split(",")[0])
        except (ValueError, IndexError):
            return RedirectResponse(
                url=request.url_for("admin:list", identity="verse"),
                status_code=400
            )
        
        # Start the background task
        task = enhance_verse_with_strongs_task.delay(verse_id)
        
        # Use referer to redirect back to the same page (detail or list)
        referer = request.headers.get("Referer")
        if referer:
            # Add task ID to the referer URL
            separator = "&" if "?" in referer else "?"
            redirect_url = f"{referer}{separator}task_started={task.id}"
            return RedirectResponse(redirect_url)
        else:
            # Fallback to list view
            redirect_url = str(request.url_for("admin:list", identity="verse")) + f"?task_started={task.id}"
            return RedirectResponse(
                url=redirect_url,
                status_code=303
            )
