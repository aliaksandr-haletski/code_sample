from sqladmin import ModelView
from server.user.models.user import SessionDailyStats


class SessionDailyStatsAdmin(ModelView, model=SessionDailyStats):
    """Admin view for SessionDailyStats"""
    
    column_list = [
        SessionDailyStats.id,
        SessionDailyStats.date,
        SessionDailyStats.total_sessions,
        SessionDailyStats.completed_sessions,
        SessionDailyStats.unique_users,
        SessionDailyStats.avg_session_duration,
        SessionDailyStats.median_session_duration,
        SessionDailyStats.created_at,
    ]
    
    column_details_list = [
        SessionDailyStats.id,
        SessionDailyStats.date,
        SessionDailyStats.total_sessions,
        SessionDailyStats.active_sessions,
        SessionDailyStats.completed_sessions,
        SessionDailyStats.avg_session_duration,
        SessionDailyStats.median_session_duration,
        SessionDailyStats.min_session_duration,
        SessionDailyStats.max_session_duration,
        SessionDailyStats.unique_users,
        SessionDailyStats.created_at,
        SessionDailyStats.updated_on,
    ]
    
    column_searchable_list = [SessionDailyStats.date]
    column_sortable_list = [
        SessionDailyStats.id,
        SessionDailyStats.date,
        SessionDailyStats.total_sessions,
        SessionDailyStats.completed_sessions,
        SessionDailyStats.unique_users,
        SessionDailyStats.created_at,
    ]
    
    column_default_sort = [(SessionDailyStats.date, True)]  # Sort by date descending
    # Make it read-only for safety
    can_create = False
    can_edit = False
    
    name = "Session Daily Stats"
    name_plural = "Session Daily Stats"
    icon = "fa-solid fa-chart-line"
