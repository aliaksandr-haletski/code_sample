from sqladmin import ModelView
from starlette.requests import Request
from sqlalchemy.ext.asyncio import AsyncSession
from server.book.models.homework import HomeworkFile
from server.user.models.user import User
from sqlalchemy import select
from server.core.postgres.setup_db import async_session


class HomeworkFileAdmin(ModelView, model=HomeworkFile):
    name = "Homework File"
    name_plural = "Homework Files"
    icon = "fa-solid fa-file"

    can_create = True
    can_edit = True
    can_delete = True

    column_list = [
        HomeworkFile.id,
        HomeworkFile.original_filename,
        HomeworkFile.filename,
        "homework",
        "uploaded_by",
        HomeworkFile.file_size,
        HomeworkFile.mime_type,
        HomeworkFile.s3_bucket,
        HomeworkFile.created_at,
    ]
    column_details_list = [
        HomeworkFile.id,
        HomeworkFile.original_filename,
        HomeworkFile.filename,
        "homework",
        "uploaded_by",
        HomeworkFile.file_size,
        HomeworkFile.mime_type,
        HomeworkFile.s3_bucket,
        HomeworkFile.s3_key,
        HomeworkFile.s3_url,
        HomeworkFile.created_at,
        HomeworkFile.updated_on,
    ]
    column_searchable_list = [
        HomeworkFile.id,
        HomeworkFile.original_filename,
        HomeworkFile.filename,
        HomeworkFile.mime_type,
        HomeworkFile.s3_bucket,
        HomeworkFile.created_at,
    ]
    column_filters = [
        # No filters for now - simple string filters cause errors
    ]
    column_sortable_list = [
        HomeworkFile.id,
        HomeworkFile.original_filename,
        HomeworkFile.file_size,
        HomeworkFile.created_at,
    ]

    form_excluded_columns = []  # Include all fields in form

    def is_visible(self, request: Request) -> bool:
        return True

    def is_accessible(self, request: Request) -> bool:
        return True

    form_ajax_refs = {
        "homework": {"fields": ["id", "title"], "page_size": 20},
        "uploaded_by": {"fields": ["id", "email", "first_name", "last_name"], "page_size": 20},
    }

    async def on_model_change(self, model, is_created, *args, **kwargs):
        """Called when a model is created or updated"""
        if is_created:
            # Generate S3 URL for new files
            from server.core.aws.s3.homework_file_manager import HomeworkFileManager
            file_manager = HomeworkFileManager()
            try:
                model.s3_url = await file_manager.get_file_url(model.s3_key)
            except Exception as e:
                # Log error but don't fail the operation
                print(f"Failed to generate S3 URL for file {model.id}: {e}")

    def format_file_size(self, value):
        """Format file size in human readable format"""
        if value is None:
            return "Unknown"
        
        # Convert to float if it's a string
        try:
            if isinstance(value, str):
                value = float(value)
            elif not isinstance(value, (int, float)):
                return "Unknown"
        except (ValueError, TypeError):
            return "Unknown"
        
        for unit in ['B', 'KB', 'MB', 'GB']:
            if value < 1024.0:
                return f"{value:.1f} {unit}"
            value /= 1024.0
        return f"{value:.1f} TB"

    def format_s3_url(self, value):
        """Format S3 URL as clickable link"""
        if value:
            return f'<a href="{value}" target="_blank">Download</a>'
        return "No URL"

    column_formatters = {
        HomeworkFile.file_size: format_file_size,
        HomeworkFile.s3_url: format_s3_url,
    }
