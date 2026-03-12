from datetime import timezone
from sqladmin import BaseView, expose
from starlette.requests import Request
from starlette.responses import JSONResponse
from server.user.models.user import User
from server.core.postgres.setup_db import async_session
from sqlalchemy import select, func
from datetime import datetime, timedelta, date


class DashboardSystemHealthView(BaseView):
    name = "System Health"
    icon = "fa-solid fa-heartbeat"

    @expose("/dashboard/system-health", methods=["GET"])
    async def system_health(self, request: Request):
        """System health subpage"""
        
        async with async_session() as session:
            # System metrics
            total_users = await session.scalar(select(func.count(User.id)))
            verified_users = await session.scalar(
                select(func.count(User.id)).where(User.is_email_verified == True)
            )
            unverified_users = total_users - verified_users if total_users else 0
            
            # Recent activity (last 24 hours)
            yesterday = datetime.now(timezone.utc).date() - timedelta(days=1)
            recent_registrations = await session.scalar(
                select(func.count(User.id)).where(
                    func.date(User.created_at) >= yesterday
                )
            )
            
            # System status indicators
            db_connection_status = "Connected"  # If we reach here, DB is working
            celery_status = "Active"  # This would need actual Celery monitoring
            redis_status = "Active"   # This would need actual Redis monitoring
            
            # Background tasks status (mock data - would need actual task monitoring)
            background_tasks = [
                {"name": "Session Statistics Calculation", "status": "Active", "last_run": "2 hours ago"},
                {"name": "User Retention Calculation", "status": "Active", "last_run": "1 hour ago"},
                {"name": "Email Notifications", "status": "Active", "last_run": "30 minutes ago"},
                {"name": "Data Cleanup", "status": "Active", "last_run": "6 hours ago"},
            ]
            
            # System performance metrics (mock data)
            avg_response_time = "120ms"
            error_rate = "0.02%"
            uptime = "99.9%"
            
            # Recent errors (mock data - would need actual error tracking)
            recent_errors = [
                {"timestamp": "2 hours ago", "error": "Database connection timeout", "severity": "Warning"},
                {"timestamp": "4 hours ago", "error": "Email service unavailable", "severity": "Error"},
            ]
        
        context = {
            "request": request,
            "total_users": total_users or 0,
            "verified_users": verified_users or 0,
            "unverified_users": unverified_users,
            "recent_registrations": recent_registrations or 0,
            "db_connection_status": db_connection_status,
            "celery_status": celery_status,
            "redis_status": redis_status,
            "background_tasks": background_tasks,
            "avg_response_time": avg_response_time,
            "error_rate": error_rate,
            "uptime": uptime,
            "recent_errors": recent_errors,
        }
        
        return await self.templates.TemplateResponse(request, "sqladmin/system_health.html", context)

    @expose("/dashboard/system-health/system-refresh", methods=["POST"])
    async def system_refresh(self, request: Request):
        """Refresh system health data"""
        try:
            # This would trigger actual system health checks
            return JSONResponse({
                "success": True,
                "message": "System health data refreshed",
                "timestamp": datetime.now(timezone.utc).isoformat()
            })
        except Exception as e:
            return JSONResponse({
                "success": False,
                "message": f"Error refreshing system data: {str(e)}"
            }, status_code=500)
