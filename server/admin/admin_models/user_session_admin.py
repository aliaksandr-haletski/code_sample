from sqladmin import ModelView
from server.user.models.user import UserSession


class UserSessionAdmin(ModelView, model=UserSession):
    """Admin view for UserSession"""
    
    column_list = [
        UserSession.id,
        UserSession.user_id,
        UserSession.session_start,
        UserSession.last_activity,
        UserSession.session_end,
        UserSession.created_at,
    ]
    
    column_details_list = [
        UserSession.id,
        UserSession.user_id,
        UserSession.session_start,
        UserSession.last_activity,
        UserSession.session_end,
        UserSession.created_at,
        UserSession.updated_on,
    ]
    
    column_searchable_list = [UserSession.user_id]
    column_sortable_list = [
        UserSession.id,
        UserSession.user_id,
        UserSession.session_start,
        UserSession.last_activity,
        UserSession.session_end,
        UserSession.created_at,
    ]
    
    column_default_sort = [(UserSession.session_start, True)]  # Sort by session start descending
    
    def format_session_start(model, attribute: str) -> str:
        """Format session_start datetime"""
        if hasattr(model, attribute) and model.session_start:
            return f"{model.session_start.strftime('%Y-%m-%d %H:%M:%S')}"
        return "N/A"

    def format_last_activity(model, attribute: str) -> str:
        """Format last_activity datetime"""
        if hasattr(model, attribute) and model.last_activity:
            return f"{model.last_activity.strftime('%Y-%m-%d %H:%M:%S')}"
        return "N/A"

    def format_session_end(model, attribute: str) -> str:
        """Format session_end datetime"""
        if hasattr(model, attribute) and model.session_end:
            return f"{model.session_end.strftime('%Y-%m-%d %H:%M:%S')}"
        return "N/A"

    # Format columns
    column_formatters = {
        UserSession.session_start: format_session_start,
        UserSession.last_activity: format_last_activity, 
        UserSession.session_end: format_session_end,
    }
    
    # Make it read-only for safety
    can_create = True
    can_edit = True
    can_delete = True
    
    name = "User Sessions"
    name_plural = "User Sessions"
    icon = "fa-solid fa-clock"
