from sqladmin import ModelView
from sqladmin.filters import BooleanFilter
from starlette.requests import Request
from server.book.models.book import ChapterProgress, Book, Chapter
from server.user.models.user import User


class ChapterProgressAdmin(ModelView, model=ChapterProgress):
    name = "Chapter Progress"
    name_plural = "Chapter Progress"
    icon = "fa-solid fa-book-open"

    can_create = True
    can_edit = True
    can_delete = True

    column_list = [
        ChapterProgress.id,
        "user",
        "book",
        "chapter",
        ChapterProgress.is_read,
        ChapterProgress.read_at,
        ChapterProgress.created_at,
        ChapterProgress.updated_on,
    ]

    column_details_list = [
        ChapterProgress.id,
        "user",
        "book",
        "chapter",
        ChapterProgress.is_read,
        ChapterProgress.read_at,
        ChapterProgress.created_at,
        ChapterProgress.updated_on,
    ]

    column_sortable_list = [
        ChapterProgress.id,
        ChapterProgress.is_read,
        ChapterProgress.read_at,
        ChapterProgress.created_at,
        ChapterProgress.updated_on,
    ]

    column_searchable_list = [
        ChapterProgress.id,
        "user.email",
        "user.first_name",
        "user.last_name",
        "book.name",
        "book.code",
        "chapter.name",
        ChapterProgress.is_read,
        ChapterProgress.read_at,
    ]

    column_filters = [
        BooleanFilter(ChapterProgress.is_read, "Is Read"),
    ]

    # Form configuration
    form_columns = [
        "user",
        "book",
        "chapter",
        ChapterProgress.is_read,
        ChapterProgress.read_at,
    ]

    # Display configuration
    column_labels = {
        ChapterProgress.id: "ID",
        "user": "User",
        "book": "Book",
        "chapter": "Chapter",
        ChapterProgress.is_read: "Is Read",
        ChapterProgress.read_at: "Read At",
        ChapterProgress.created_at: "Created At",
        ChapterProgress.updated_on: "Updated On",
    }

    # Default sorting
    column_default_sort = [(ChapterProgress.created_at, True)]

    # Pagination
    page_size = 50
    page_size_options = [25, 50, 100, 200]

    # Export configuration
    can_export = True
    export_max_rows = 1000

    # Search configuration
    def search_placeholder(self):
        return "Search by user, book, chapter, or status..."

    # Custom formatters
    def format_user(self, request, obj, name):
        """Format user display"""
        if obj.user:
            return f"{obj.user.first_name} {obj.user.last_name} ({obj.user.email})"
        return "N/A"

    def format_book(self, request, obj, name):
        """Format book display"""
        if obj.book:
            return f"{obj.book.name} ({obj.book.code})"
        return "N/A"

    def format_chapter(self, request, obj, name):
        """Format chapter display"""
        if obj.chapter:
            return f"{obj.chapter.name} (Order: {obj.chapter.order})"
        return "N/A"

    def format_is_read(self, request, obj, name):
        """Format is_read display"""
        if obj.is_read:
            return "✅ Read"
        return "❌ Unread"

    def format_read_at(self, request, obj, name):
        """Format read_at display"""
        if obj.read_at:
            return obj.read_at.strftime("%Y-%m-%d %H:%M:%S")
        return "Not read"

    # Custom actions
    def can_view_details(self, request: Request) -> bool:
        """Allow viewing details"""
        return True

    def can_edit(self, request: Request) -> bool:
        """Allow editing"""
        return True

    def can_delete(self, request: Request) -> bool:
        """Allow deletion"""
        return True

    def can_create(self, request: Request) -> bool:
        """Allow creation"""
        return True
