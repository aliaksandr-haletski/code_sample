from sqladmin import ModelView
from sqlalchemy.orm import selectinload
from typing import List, Any
from sqlalchemy import select

from server.user.models.user import SurveyQuestion, WeeklySurvey, SurveyQuestionTemplate
from server.core.postgres.setup_db import async_session


class SurveyQuestionAdmin(ModelView, model=SurveyQuestion):
    column_list = [
        SurveyQuestion.id,
        SurveyQuestion.title,
        SurveyQuestion.question_type,
        SurveyQuestion.is_required,
        SurveyQuestion.order,
        SurveyQuestion.weekly_survey_id,
        SurveyQuestion.template_id,
        SurveyQuestion.created_at
    ]
    
    column_details_list = [
        SurveyQuestion.id,
        SurveyQuestion.title,
        SurveyQuestion.description,
        SurveyQuestion.question_type,
        SurveyQuestion.is_required,
        SurveyQuestion.order,
        SurveyQuestion.options,
        SurveyQuestion.weekly_survey_id,
        SurveyQuestion.template_id,
        SurveyQuestion.created_at,
        SurveyQuestion.updated_on
    ]
    
    column_searchable_list = [
        SurveyQuestion.title,
        SurveyQuestion.description,
        SurveyQuestion.question_type,
        SurveyQuestion.weekly_survey_id,
        SurveyQuestion.template_id
    ]
    
    column_sortable_list = [
        SurveyQuestion.id,
        SurveyQuestion.title,
        SurveyQuestion.question_type,
        SurveyQuestion.order,
        SurveyQuestion.weekly_survey_id,
        SurveyQuestion.created_at
    ]
    
    column_default_sort = [(SurveyQuestion.weekly_survey_id, True), (SurveyQuestion.order, True)]
    
    column_labels = {
        SurveyQuestion.id: "ID",
        SurveyQuestion.title: "Title",
        SurveyQuestion.description: "Description",
        SurveyQuestion.question_type: "Question Type",
        SurveyQuestion.is_required: "Required",
        SurveyQuestion.order: "Order",
        SurveyQuestion.options: "Options",
        SurveyQuestion.weekly_survey_id: "Weekly Survey ID",
        SurveyQuestion.template_id: "Template ID",
        SurveyQuestion.created_at: "Created At",
        SurveyQuestion.updated_on: "Updated On"
    }
    
    column_formatters = {
        SurveyQuestion.options: lambda m, v: str(v) if v else "None"
    }
    
    form_columns = [
        SurveyQuestion.weekly_survey_id,
        SurveyQuestion.template_id,
        SurveyQuestion.title,
        SurveyQuestion.description,
        SurveyQuestion.question_type,
        SurveyQuestion.is_required,
        SurveyQuestion.order,
        SurveyQuestion.options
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
    search_columns = [SurveyQuestion.title, SurveyQuestion.description]
    
    # Export
    can_export = True
    export_columns = [
        SurveyQuestion.id,
        SurveyQuestion.title,
        SurveyQuestion.question_type,
        SurveyQuestion.is_required,
        SurveyQuestion.order,
        SurveyQuestion.weekly_survey_id,
        SurveyQuestion.template_id
    ]
    
    # Custom actions
    async def on_model_change(self, data, model, is_created, request):
        """Custom logic when model is created or updated"""
        if is_created:
            # Set default order if not provided
            if not model.order:
                async with async_session() as session:
                    result = await session.execute(
                        select(SurveyQuestion.order)
                        .where(SurveyQuestion.weekly_survey_id == model.weekly_survey_id)
                        .order_by(SurveyQuestion.order.desc())
                        .limit(1)
                    )
                    max_order = result.scalar()
                    model.order = (max_order or 0) + 1
