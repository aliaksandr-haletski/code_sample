from sqladmin import ModelView
from server.book.models.book import ReadingProgress


class ReadingProgressAdmin(ModelView, model=ReadingProgress):
    """Admin panel for ReadingProgress model"""
    
    name = "Reading Progress"
    name_plural = "Reading Progress"
    icon = "fa-solid fa-book-open"
    
    column_list = [
        ReadingProgress.id,
        ReadingProgress.user_id,
        ReadingProgress.book_id,
        ReadingProgress.last_read_chapter_id,
        ReadingProgress.last_read_verse_id,
        ReadingProgress.is_completed,
        ReadingProgress.read_at,
        ReadingProgress.created_at
    ]
    
    column_searchable_list = [
        ReadingProgress.user_id,
        ReadingProgress.book_id,
        ReadingProgress.last_read_chapter_id,
        ReadingProgress.last_read_verse_id
    ]
    
    column_sortable_list = [
        ReadingProgress.id,
        ReadingProgress.user_id,
        ReadingProgress.book_id,
        ReadingProgress.last_read_chapter_id,
        ReadingProgress.last_read_verse_id,
        ReadingProgress.is_completed,
        ReadingProgress.read_at,
        ReadingProgress.created_at
    ]
    
    column_default_sort = (ReadingProgress.created_at, True)  # Sort by created_at desc
    
    can_create = True
    can_edit = True
    can_delete = True
    can_view_details = True
    
    # Form configuration
    form_include_pk = False
    form_excluded_columns = [
        ReadingProgress.created_at,
        ReadingProgress.updated_on
    ]
    
    # Details view
    column_details_list = [
        ReadingProgress.id,
        ReadingProgress.user_id,
        ReadingProgress.book_id,
        ReadingProgress.last_read_chapter_id,
        ReadingProgress.last_read_verse_id,
        ReadingProgress.is_completed,
        ReadingProgress.read_at,
        ReadingProgress.notes,
        ReadingProgress.created_at,
        ReadingProgress.updated_on
    ]
    
    # No custom formatters for now - let SQLAdmin handle default formatting
    
    # Prevent lazy loading issues in admin panel
    def get_model_objects(self, request, *args, **kwargs):
        """Override to prevent lazy loading issues"""
        from sqlalchemy.orm import selectinload
        
        query = self.model_query(request)
        # Eagerly load relationships to avoid lazy loading in __str__
        query = query.options(
            selectinload(ReadingProgress.book),
            selectinload(ReadingProgress.last_read_chapter),
            selectinload(ReadingProgress.last_read_verse)
        )
        return query
