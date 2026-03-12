from sqladmin import ModelView
from sqlalchemy.orm import selectinload
from typing import List, Any
from sqlalchemy import select

from server.user.models.user import SurveyQuestionTemplate
from server.core.postgres.setup_db import async_session


class SurveyQuestionTemplateAdmin(ModelView, model=SurveyQuestionTemplate):
    column_list = [
        SurveyQuestionTemplate.id,
        SurveyQuestionTemplate.title,
        SurveyQuestionTemplate.question_type,
        SurveyQuestionTemplate.is_required,
        SurveyQuestionTemplate.order,
        SurveyQuestionTemplate.is_active,
        SurveyQuestionTemplate.created_at,
        SurveyQuestionTemplate.updated_on
    ]
    
    column_details_list = [
        SurveyQuestionTemplate.id,
        SurveyQuestionTemplate.title,
        SurveyQuestionTemplate.description,
        SurveyQuestionTemplate.question_type,
        SurveyQuestionTemplate.is_required,
        SurveyQuestionTemplate.order,
        SurveyQuestionTemplate.options,
        SurveyQuestionTemplate.is_active,
        SurveyQuestionTemplate.created_at,
        SurveyQuestionTemplate.updated_on
    ]
    
    column_searchable_list = [
        SurveyQuestionTemplate.title,
        SurveyQuestionTemplate.description,
        SurveyQuestionTemplate.question_type
    ]
    
    column_sortable_list = [
        SurveyQuestionTemplate.id,
        SurveyQuestionTemplate.title,
        SurveyQuestionTemplate.question_type,
        SurveyQuestionTemplate.order,
        SurveyQuestionTemplate.is_active,
        SurveyQuestionTemplate.created_at
    ]
    
    column_default_sort = [(SurveyQuestionTemplate.order, True), (SurveyQuestionTemplate.created_at, False)]
    
    column_labels = {
        SurveyQuestionTemplate.id: "ID",
        SurveyQuestionTemplate.title: "Title",
        SurveyQuestionTemplate.description: "Description",
        SurveyQuestionTemplate.question_type: "Question Type",
        SurveyQuestionTemplate.is_required: "Required",
        SurveyQuestionTemplate.order: "Order",
        SurveyQuestionTemplate.options: "Options",
        SurveyQuestionTemplate.is_active: "Active",
        SurveyQuestionTemplate.created_at: "Created At",
        SurveyQuestionTemplate.updated_on: "Updated On"
    }
    
    column_formatters = {
        SurveyQuestionTemplate.options: lambda m, v: str(v) if v else "None"
    }
    
    form_columns = [
        SurveyQuestionTemplate.title,
        SurveyQuestionTemplate.description,
        SurveyQuestionTemplate.question_type,
        SurveyQuestionTemplate.is_required,
        SurveyQuestionTemplate.order,
        SurveyQuestionTemplate.options,
        SurveyQuestionTemplate.is_active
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
    search_columns = [SurveyQuestionTemplate.title, SurveyQuestionTemplate.description]
    
    # Export
    can_export = True
    export_columns = [
        SurveyQuestionTemplate.id,
        SurveyQuestionTemplate.title,
        SurveyQuestionTemplate.question_type,
        SurveyQuestionTemplate.is_required,
        SurveyQuestionTemplate.order,
        SurveyQuestionTemplate.is_active
    ]
    
    # Custom actions
    async def on_model_change(self, data, model, is_created, request):
        """Custom logic when model is created or updated"""
        if is_created:
            # Set default order if not provided
            if not model.order:
                async with async_session() as session:
                    result = await session.execute(
                        select(SurveyQuestionTemplate.order)
                        .where(SurveyQuestionTemplate.is_active == True)
                        .order_by(SurveyQuestionTemplate.order.desc())
                        .limit(1)
                    )
                    max_order = result.scalar()
                    model.order = (max_order or 0) + 1
