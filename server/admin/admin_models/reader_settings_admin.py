from sqladmin import ModelView
from server.user.models.user import ReaderSettings


class ReaderSettingsAdmin(ModelView, model=ReaderSettings):
    """Admin interface for ReaderSettings model"""
    
    name = "Reader Settings"
    name_plural = "Reader Settings"
    
    # Columns to display in the list view
    column_list = [
        ReaderSettings.id,
        ReaderSettings.user_id,
        ReaderSettings.font_size,
        ReaderSettings.font_weight,
        ReaderSettings.created_at,
        ReaderSettings.updated_on
    ]
    
    # Columns that can be searched
    column_searchable_list = [
        ReaderSettings.user_id,
        ReaderSettings.font_size,
        ReaderSettings.font_weight
    ]
    
    # Columns that can be filtered
    column_filters = [
        # No filters for now - simple string filters cause errors
    ]
    
    # Columns that can be sorted
    column_sortable_list = [
        ReaderSettings.id,
        ReaderSettings.user_id,
        ReaderSettings.font_size,
        ReaderSettings.font_weight,
        ReaderSettings.created_at,
        ReaderSettings.updated_on
    ]
    
    # Form fields for creating/editing
    form_columns = [
        ReaderSettings.user_id,
        ReaderSettings.font_size,
        ReaderSettings.font_weight
    ]
    
    # Fields that are read-only
    form_readonly_fields = [
        ReaderSettings.id,
        ReaderSettings.created_at,
        ReaderSettings.updated_on
    ]
    
    # Validation rules
    form_args = {
        "font_size": {
            "validators": [],
            "description": "Font size in pixels (8-72)"
        },
        "font_weight": {
            "validators": [],
            "description": "Font weight: normal, bold, or 100-900"
        }
    }
