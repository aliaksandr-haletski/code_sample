from datetime import timezone
from sqladmin import BaseView, expose
from starlette.requests import Request
from starlette.responses import JSONResponse
from server.user.models.user import User, SessionDailyStats, UserRetentionStats, UserActivity
from server.core.postgres.setup_db import async_session
from server.core.celery.tasks import calculate_session_daily_stats_last_30_days, calculate_user_retention_daily
from sqlalchemy import select, func, cast, Date
from datetime import datetime, timedelta, date


class DashboardUserAnalyticsView(BaseView):
    name = "User Analytics"
    icon = "fa-solid fa-users"

    @expose("/dashboard/user-analytics", methods=["GET"])
    async def user_analytics(self, request: Request):
        """User analytics subpage with charts"""
        
        async with async_session() as session:
            # User registration data for last 45 days
            reg_labels = []
            reg_counts = []
            act_counts = []
            
            date_cursor = datetime.now(timezone.utc).date() - timedelta(days=44)
            for _ in range(45):
                reg_count = await session.scalar(
                    select(func.count(User.id)).where(
                        cast(User.created_at, Date) == date_cursor
                    )
                )
                act_count = await session.scalar(
                    select(func.count(User.id)).where(
                        cast(User.created_at, Date) == date_cursor,
                        User.is_email_verified == True
                    )
                )
                
                reg_labels.append(date_cursor.strftime("%m/%d"))
                reg_counts.append(reg_count or 0)
                act_counts.append(act_count or 0)
                
                date_cursor += timedelta(days=1)
            
            # Session statistics for last 45 days
            session_labels = []
            session_totals = []
            session_completed = []
            session_users = []
            session_avg_duration = []
            
            date_cursor = datetime.now(timezone.utc).date() - timedelta(days=44)
            for _ in range(45):
                session_stats = await session.scalar(
                    select(SessionDailyStats).where(
                        SessionDailyStats.date == date_cursor
                    )
                )
                
                session_labels.append(date_cursor.strftime("%m/%d"))
                session_totals.append(session_stats.total_sessions if session_stats else 0)
                session_completed.append(session_stats.completed_sessions if session_stats else 0)
                session_users.append(session_stats.unique_users if session_stats else 0)
                session_avg_duration.append(session_stats.avg_session_duration if session_stats else 0)
                
                date_cursor += timedelta(days=1)
            
            # User retention data for last 45 days
            retention_labels = []
            retention_day1 = []
            retention_day7 = []
            retention_day30 = []
            
            date_cursor = datetime.now(timezone.utc).date() - timedelta(days=44)
            for _ in range(45):
                retention_stats = await session.scalar(
                    select(UserRetentionStats).where(
                        UserRetentionStats.cohort_date == date_cursor
                    )
                )
                
                retention_labels.append(date_cursor.strftime("%m/%d"))
                retention_day1.append(retention_stats.day1_retention_rate if retention_stats else 0)
                retention_day7.append(retention_stats.day7_retention_rate if retention_stats else 0)
                retention_day30.append(retention_stats.day30_retention_rate if retention_stats else 0)
                
                date_cursor += timedelta(days=1)
            
            # User activity data for last 45 days
            activity_labels = []
            activity_users = []
            
            date_cursor = datetime.now(timezone.utc).date() - timedelta(days=44)
            for _ in range(45):
                activity_count = await session.scalar(
                    select(func.count(UserActivity.id)).where(
                        cast(UserActivity.date, Date) == date_cursor
                    )
                )
                
                activity_labels.append(date_cursor.strftime("%m/%d"))
                activity_users.append(activity_count or 0)
                
                date_cursor += timedelta(days=1)
        
        context = {
            "request": request,
            "reg_labels": reg_labels,
            "reg_counts": reg_counts,
            "act_counts": act_counts,
            "session_labels": session_labels,
            "session_totals": session_totals,
            "session_completed": session_completed,
            "session_users": session_users,
            "session_avg_duration": session_avg_duration,
            "retention_labels": retention_labels,
            "retention_day1": retention_day1,
            "retention_day7": retention_day7,
            "retention_day30": retention_day30,
            "activity_labels": activity_labels,
            "activity_users": activity_users,
        }
        
        return await self.templates.TemplateResponse(request, "sqladmin/user_analytics.html", context)

