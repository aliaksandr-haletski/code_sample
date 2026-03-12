from sqladmin import ModelView
from sqlalchemy.orm import selectinload
from typing import List, Any
from sqlalchemy import select

from server.user.models.user import WeeklySurvey, User
from server.core.postgres.setup_db import async_session


class WeeklySurveyAdmin(ModelView, model=WeeklySurvey):
    column_list = [
        WeeklySurvey.id,
        WeeklySurvey.user_id,
        WeeklySurvey.week_start_date,
        WeeklySurvey.submitted_at,
        WeeklySurvey.created_at
    ]
    
    column_details_list = [
        WeeklySurvey.id,
        WeeklySurvey.user_id,
        WeeklySurvey.week_start_date,
        WeeklySurvey.submitted_at,
        WeeklySurvey.created_at,
        WeeklySurvey.updated_on
    ]
    
    column_searchable_list = [
        WeeklySurvey.user_id,
        WeeklySurvey.week_start_date
    ]
    
    column_sortable_list = [
        WeeklySurvey.id,
        WeeklySurvey.user_id,
        WeeklySurvey.week_start_date,
        WeeklySurvey.submitted_at,
        WeeklySurvey.created_at
    ]
    
    column_default_sort = [(WeeklySurvey.week_start_date, False), (WeeklySurvey.created_at, False)]
    
    column_labels = {
        WeeklySurvey.id: "ID",
        WeeklySurvey.user_id: "User ID",
        WeeklySurvey.week_start_date: "Week Start Date",
        WeeklySurvey.submitted_at: "Submitted At",
        WeeklySurvey.created_at: "Created At",
        WeeklySurvey.updated_on: "Updated On"
    }
    
    form_columns = [
        WeeklySurvey.user_id,
        WeeklySurvey.week_start_date,
        WeeklySurvey.submitted_at,
        WeeklySurvey.created_at,
        WeeklySurvey.updated_on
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
    search_columns = [WeeklySurvey.user_id]
    
    # Export
    can_export = True
    export_columns = [
        WeeklySurvey.id,
        WeeklySurvey.user_id,
        WeeklySurvey.week_start_date,
        WeeklySurvey.submitted_at,
        WeeklySurvey.created_at
    ]
    
    # Custom actions
    async def on_model_change(self, data, model, is_created, request):
        """Custom logic when model is created or updated"""
        if is_created:
            # Validate that week_start_date is a Monday
            if model.week_start_date.weekday() != 0:  # 0 = Monday
                from datetime import timedelta
                # Adjust to the previous Monday
                days_to_subtract = model.week_start_date.weekday()
                model.week_start_date = model.week_start_date - timedelta(days=days_to_subtract)
    
    # Custom filters
    column_filters = [
        # No filters for now - simple string filters cause errors
    ]
    
