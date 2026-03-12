from sqladmin import ModelView
from sqlalchemy.orm import selectinload
from typing import List, Any
from sqlalchemy import select

from server.user.models.user import DailySurvey, User
from server.core.postgres.setup_db import async_session


class DailySurveyAdmin(ModelView, model=DailySurvey):
    column_list = [
        DailySurvey.id,
        DailySurvey.user_id,
        DailySurvey.date,
        DailySurvey.faithful,
        DailySurvey.available,
        DailySurvey.intentional,
        DailySurvey.trustworthy,
        DailySurvey.helpful,
        DailySurvey.submitted_at
    ]
    
    column_details_list = [
        DailySurvey.id,
        DailySurvey.user_id,
        DailySurvey.date,
        DailySurvey.submitted_at,
        DailySurvey.faithful,
        DailySurvey.available,
        DailySurvey.intentional,
        DailySurvey.trustworthy,
        DailySurvey.helpful,
        DailySurvey.created_at,
        DailySurvey.updated_on
    ]
    
    column_searchable_list = [
        DailySurvey.user_id,
        DailySurvey.date,
        DailySurvey.faithful,
        DailySurvey.available,
        DailySurvey.intentional,
        DailySurvey.trustworthy,
        DailySurvey.helpful
    ]
    
    column_sortable_list = [
        DailySurvey.id,
        DailySurvey.user_id,
        DailySurvey.date,
        DailySurvey.faithful,
        DailySurvey.available,
        DailySurvey.intentional,
        DailySurvey.trustworthy,
        DailySurvey.helpful,
        DailySurvey.submitted_at,
        DailySurvey.created_at
    ]
    
    column_default_sort = [(DailySurvey.date, False), (DailySurvey.created_at, False)]
    
    column_labels = {
        DailySurvey.id: "ID",
        DailySurvey.user_id: "User ID",
        DailySurvey.date: "Date",
        DailySurvey.submitted_at: "Submitted At",
        DailySurvey.faithful: "Faithful Follower",
        DailySurvey.available: "Available Servant",
        DailySurvey.intentional: "Intentional Learner",
        DailySurvey.trustworthy: "Trustworthy Friend",
        DailySurvey.helpful: "Helpful Guide",
        DailySurvey.created_at: "Created At",
        DailySurvey.updated_on: "Updated On"
    }
    
    def format_faithful(model, attribute: str) -> str:
        """Format faithful rating"""
        value = getattr(model, 'faithful', None)
        return f"⭐ {value}/10" if value is not None else "❌ Not rated"
    
    def format_available(model, attribute: str) -> str:
        """Format available rating"""
        value = getattr(model, 'available', None)
        return f"⭐ {value}/10" if value is not None else "❌ Not rated"
    
    def format_intentional(model, attribute: str) -> str:
        """Format intentional rating"""
        value = getattr(model, 'intentional', None)
        return f"⭐ {value}/10" if value is not None else "❌ Not rated"
    
    def format_trustworthy(model, attribute: str) -> str:
        """Format trustworthy rating"""
        value = getattr(model, 'trustworthy', None)
        return f"⭐ {value}/10" if value is not None else "❌ Not rated"
    
    def format_helpful(model, attribute: str) -> str:
        """Format helpful rating"""
        value = getattr(model, 'helpful', None)
        return f"⭐ {value}/10" if value is not None else "❌ Not rated"
    
    column_formatters = {
        DailySurvey.faithful: format_faithful,
        DailySurvey.available: format_available,
        DailySurvey.intentional: format_intentional,
        DailySurvey.trustworthy: format_trustworthy,
        DailySurvey.helpful: format_helpful,
    }
    
    form_columns = [
        DailySurvey.user_id,
        DailySurvey.date,
        DailySurvey.submitted_at,
        DailySurvey.faithful,
        DailySurvey.available,
        DailySurvey.intentional,
        DailySurvey.trustworthy,
        DailySurvey.helpful
    ]
    
    form_ajax_refs = {
        # No ajax refs needed for this model
    }
    
    # Permissions
    can_create = True
    can_edit = True
    can_delete = True
    can_view_details = True
    
    # Pagination
    page_size = 20
    page_size_options = [10, 20, 50, 100]
    
    # Search
    search_columns = [DailySurvey.faithful, DailySurvey.available, DailySurvey.intentional, DailySurvey.trustworthy, DailySurvey.helpful]
    
    # Export
    can_export = True
    export_columns = [
        DailySurvey.id,
        DailySurvey.user_id,
        DailySurvey.date,
        DailySurvey.submitted_at,
        DailySurvey.faithful,
        DailySurvey.available,
        DailySurvey.intentional,
        DailySurvey.trustworthy,
        DailySurvey.helpful,
        DailySurvey.created_at
    ]
    
    # Custom actions
    
    # Custom filters
    column_filters = [
        # No filters for now - simple string filters cause errors
    ]
    
    # Form validation
    form_args = {
        "user_id": {
            "validators": [],
            "description": "ID of the user who submitted the survey"
        },
        "date": {
            "validators": [],
            "description": "Date of the survey"
        },
        "faithful": {
            "validators": [],
            "description": "F - Faithful Follower (0-10 rating)",
            "render_kw": {"min": 0, "max": 10, "step": 1}
        },
        "available": {
            "validators": [],
            "description": "A - Available Servant (0-10 rating)",
            "render_kw": {"min": 0, "max": 10, "step": 1}
        },
        "intentional": {
            "validators": [],
            "description": "I - Intentional Learner (0-10 rating)",
            "render_kw": {"min": 0, "max": 10, "step": 1}
        },
        "trustworthy": {
            "validators": [],
            "description": "T - Trustworthy Friend (0-10 rating)",
            "render_kw": {"min": 0, "max": 10, "step": 1}
        },
        "helpful": {
            "validators": [],
            "description": "H - Helpful Guide (0-10 rating)",
            "render_kw": {"min": 0, "max": 10, "step": 1}
        }
    }
    
    # Custom properties for better UX
    name = "Daily Survey"
    name_plural = "Daily Surveys"
    icon = "fa-solid fa-calendar-day"
    
    # Better default sorting
    column_default_sort = [(DailySurvey.date, False)]
    
    # Enhanced search functionality
    search_columns = [
        DailySurvey.user_id,
        DailySurvey.faithful,
        DailySurvey.available,
        DailySurvey.intentional,
        DailySurvey.trustworthy,
        DailySurvey.helpful
    ]
    
    # Custom validation
    async def on_model_change(self, data, model, is_created, request):
        """Custom logic when model is created or updated"""
        if is_created:
            # Set default date to today if not provided
            if not model.date:
                from datetime import datetime, timezone
                model.date = datetime.now(timezone.utc)
        
        # Validate rating values (0-10)
        rating_fields = ['faithful', 'available', 'intentional', 'trustworthy', 'helpful']
        for field in rating_fields:
            value = getattr(model, field, None)
            if value is not None and (value < 0 or value > 10):
                raise ValueError(f"{field} rating must be between 0 and 10")
    
    # Custom display methods
    def format_rating(self, value):
        """Format rating with visual indicators"""
        if value is None:
            return "❌ Not rated"
        elif value >= 8:
            return f"🟢 {value}/10 (Excellent)"
        elif value >= 6:
            return f"🟡 {value}/10 (Good)"
        elif value >= 4:
            return f"🟠 {value}/10 (Fair)"
        else:
            return f"🔴 {value}/10 (Needs Improvement)"
