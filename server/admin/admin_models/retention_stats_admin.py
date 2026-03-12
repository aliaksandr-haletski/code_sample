from sqladmin import ModelView
from server.user.models.user import UserRetentionStats


class UserRetentionStatsAdmin(ModelView, model=UserRetentionStats):
    """Admin view for UserRetentionStats"""
    
    column_list = [
        UserRetentionStats.id,
        UserRetentionStats.cohort_date,
        UserRetentionStats.day1_retention_rate,
        UserRetentionStats.day7_retention_rate,
        UserRetentionStats.day30_retention_rate,
        UserRetentionStats.created_at,
    ]
    
    column_details_list = [
        UserRetentionStats.id,
        UserRetentionStats.cohort_date,
        UserRetentionStats.day1_retention_rate,
        UserRetentionStats.day7_retention_rate,
        UserRetentionStats.day30_retention_rate,
        UserRetentionStats.created_at,
        UserRetentionStats.updated_on,
    ]
    
    column_searchable_list = [UserRetentionStats.cohort_date]
    column_sortable_list = [
        UserRetentionStats.id,
        UserRetentionStats.cohort_date,
        UserRetentionStats.day1_retention_rate,
        UserRetentionStats.day7_retention_rate,
        UserRetentionStats.day30_retention_rate,
        UserRetentionStats.created_at,
    ]
    
    column_default_sort = [(UserRetentionStats.cohort_date, True)]  # Sort by cohort date descending
    
    # Make it read-only for safety
    can_create = False
    can_edit = False
    can_delete = False
    
    name = "User Retention Stats"
    name_plural = "User Retention Stats"
    icon = "fa-solid fa-chart-line"
