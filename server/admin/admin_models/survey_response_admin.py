from sqladmin import ModelView, filters
from sqlalchemy.orm import selectinload
from typing import List, Any
from sqlalchemy import select

from server.user.models.user import SurveyResponse, User, WeeklySurvey, SurveyQuestion
from server.core.postgres.setup_db import async_session


class SurveyResponseAdmin(ModelView, model=SurveyResponse):
    column_list = [
        SurveyResponse.id,
        SurveyResponse.student_id,
        SurveyResponse.weekly_survey_id,
        SurveyResponse.question_id,
        SurveyResponse.text_response,
        SurveyResponse.numeric_response,
        SurveyResponse.boolean_response,
        SurveyResponse.created_at
    ]
    
    column_details_list = [
        SurveyResponse.id,
        SurveyResponse.student_id,
        SurveyResponse.weekly_survey_id,
        SurveyResponse.question_id,
        SurveyResponse.text_response,
        SurveyResponse.numeric_response,
        SurveyResponse.boolean_response,
        SurveyResponse.json_response,
        SurveyResponse.created_at,
        SurveyResponse.updated_on
    ]
    
    column_searchable_list = [
        SurveyResponse.student_id,
        SurveyResponse.weekly_survey_id,
        SurveyResponse.question_id,
        SurveyResponse.text_response
    ]
    
    column_sortable_list = [
        SurveyResponse.id,
        SurveyResponse.student_id,
        SurveyResponse.weekly_survey_id,
        SurveyResponse.question_id,
        SurveyResponse.created_at
    ]
    
    column_default_sort = [(SurveyResponse.created_at, False)]
    
    column_labels = {
        SurveyResponse.id: "ID",
        SurveyResponse.student_id: "Student ID",
        SurveyResponse.weekly_survey_id: "Weekly Survey ID",
        SurveyResponse.question_id: "Question ID",
        SurveyResponse.text_response: "Text Response",
        SurveyResponse.numeric_response: "Numeric Response",
        SurveyResponse.boolean_response: "Boolean Response",
        SurveyResponse.json_response: "JSON Response",
        SurveyResponse.created_at: "Created At",
        SurveyResponse.updated_on: "Updated On"
    }
    
    column_formatters = {
        SurveyResponse.json_response: lambda m, v: str(v) if v else "None",
        SurveyResponse.text_response: lambda m, v: (v[:100] + "...") if v and len(v) > 100 else v
    }
    
    form_columns = [
        SurveyResponse.student_id,
        SurveyResponse.weekly_survey_id,
        SurveyResponse.question_id,
        SurveyResponse.text_response,
        SurveyResponse.numeric_response,
        SurveyResponse.boolean_response,
        SurveyResponse.json_response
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
    search_columns = [SurveyResponse.text_response]
    
    # Export
    can_export = True
    export_columns = [
        SurveyResponse.id,
        SurveyResponse.student_id,
        SurveyResponse.weekly_survey_id,
        SurveyResponse.question_id,
        SurveyResponse.text_response,
        SurveyResponse.numeric_response,
        SurveyResponse.boolean_response,
        SurveyResponse.created_at
    ]
    
    # Custom actions
    async def on_model_change(self, data, model, is_created, request):
        """Custom logic when model is created or updated"""
        # Validate that only one response type is filled
        response_types = [
            model.text_response is not None,
            model.numeric_response is not None,
            model.boolean_response is not None,
            model.json_response is not None
        ]
        
        if sum(response_types) > 1:
            raise ValueError("Only one response type should be filled")
    
    # Custom filters
    column_filters = [
        filters.BooleanFilter(SurveyResponse.student_id),
        filters.BooleanFilter(SurveyResponse.weekly_survey_id),
        filters.BooleanFilter(SurveyResponse.question_id),
        filters.BooleanFilter(SurveyResponse.created_at)
    ]
