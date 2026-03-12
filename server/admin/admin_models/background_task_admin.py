from sqladmin import ModelView
from sqladmin.filters import StaticValuesFilter
from server.user.models.background_task import BackgroundTask


class BackgroundTaskAdmin(ModelView, model=BackgroundTask):
    name = "Background Tasks"
    icon = "fa-solid fa-tasks"
    
    column_list = [
        BackgroundTask.id,
        BackgroundTask.task_id,
        BackgroundTask.name,
        BackgroundTask.status,
        BackgroundTask.created_at,
        BackgroundTask.updated_on,
    ]
    
    column_details_list = [
        BackgroundTask.id,
        BackgroundTask.task_id,
        BackgroundTask.name,
        BackgroundTask.status,
        BackgroundTask.args,
        BackgroundTask.result,
        BackgroundTask.error,
        BackgroundTask.created_at,
        BackgroundTask.updated_on,
    ]
    
    column_searchable_list = [
        BackgroundTask.task_id,
        BackgroundTask.name,
        BackgroundTask.status,
    ]
    
    column_sortable_list = [
        BackgroundTask.id,
        BackgroundTask.task_id,
        BackgroundTask.name,
        BackgroundTask.status,
        BackgroundTask.created_at,
        BackgroundTask.updated_on,
    ]
    
    column_filters = [
        StaticValuesFilter(BackgroundTask.status, title="Task Status", values=[
            ("PENDING", "Pending"),
            ("STARTED", "Started"),
            ("SUCCESS", "Success"),
            ("FAILURE", "Failure")
        ]),
    ]
    
    # Custom formatters
    def format_status(model, attribute: str) -> str:
        """Format status with color coding"""
        status = getattr(model, attribute)
        status_colors = {
            "PENDING": "🟡",
            "STARTED": "🔵", 
            "SUCCESS": "🟢",
            "FAILURE": "🔴"
        }
        return f"{status_colors.get(status, '⚪')} {status}"
    
    def format_args(model, attribute: str) -> str:
        """Format args JSON"""
        if hasattr(model, attribute) and model.args:
            import json
            try:
                return json.dumps(model.args, indent=2)[:200] + "..." if len(str(model.args)) > 200 else json.dumps(model.args, indent=2)
            except:
                return str(model.args)[:200] + "..." if len(str(model.args)) > 200 else str(model.args)
        return "N/A"
    
    def format_result(model, attribute: str) -> str:
        """Format result JSON"""
        if hasattr(model, attribute) and model.result:
            import json
            try:
                return json.dumps(model.result, indent=2)[:200] + "..." if len(str(model.result)) > 200 else json.dumps(model.result, indent=2)
            except:
                return str(model.result)[:200] + "..." if len(str(model.result)) > 200 else str(model.result)
        return "N/A"
    
    def format_error(model, attribute: str) -> str:
        """Format error message"""
        if hasattr(model, attribute) and model.error:
            return model.error[:200] + "..." if len(model.error) > 200 else model.error
        return "N/A"
    
    def format_created_at(model, attribute: str) -> str:
        """Format created_at datetime"""
        if hasattr(model, attribute) and model.created_at:
            return f"{model.created_at.strftime('%Y-%m-%d %H:%M:%S')}"
        return "N/A"
    
    def format_updated_on(model, attribute: str) -> str:
        """Format updated_on datetime"""
        if hasattr(model, attribute) and model.updated_on:
            return f"{model.updated_on.strftime('%Y-%m-%d %H:%M:%S')}"
        return "N/A"
    
    column_formatters = {
        BackgroundTask.status: format_status,
        BackgroundTask.args: format_args,
        BackgroundTask.result: format_result,
        BackgroundTask.error: format_error,
        BackgroundTask.created_at: format_created_at,
        BackgroundTask.updated_on: format_updated_on,
    }
    
    # Make it read-only since tasks are managed by Celery
    can_create = False
    can_edit = False
    can_delete = False
    
    # Set page size
    page_size = 50
    page_size_options = [25, 50, 100, 200]
    
    # Set default sort
    column_default_sort = [(BackgroundTask.created_at, True)]  # Sort by created_at desc
