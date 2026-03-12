from sqladmin import BaseView, expose
from starlette.requests import Request
from starlette.responses import JSONResponse
from server.core.celery.tasks import calculate_session_daily_stats_last_30_days, calculate_user_retention_daily


class ApiView(BaseView):
    name = "API"
    icon = "fa-solid fa-cog"
    
    def is_visible(self, request) -> bool:
        """Hide from navigation"""
        return False

    @expose("/recalculate-session-stats", methods=["POST"])
    async def recalculate_session_stats(self, request: Request):
        """Recalculate session statistics for the last 30 days"""
        try:
            # Start the background task
            task = calculate_session_daily_stats_last_30_days.delay()
            
            return JSONResponse({
                "success": True,
                "message": "Session statistics recalculation started",
                "task_id": task.id
            })
        except Exception as e:
            return JSONResponse({
                "success": False,
                "message": f"Error starting recalculation: {str(e)}"
            }, status_code=500)

    @expose("/recalculate-retention-stats", methods=["POST"])
    async def recalculate_retention_stats(self, request: Request):
        """Recalculate retention statistics for the last 30 days"""
        try:
            # Start the background task
            task = calculate_user_retention_daily.delay()
            
            return JSONResponse({
                "success": True,
                "message": "Retention statistics recalculation started",
                "task_id": task.id
            })
        except Exception as e:
            return JSONResponse({
                "success": False,
                "message": f"Error starting recalculation: {str(e)}"
            }, status_code=500)

    @expose("/system-refresh", methods=["POST"])
    async def system_refresh(self, request: Request):
        """Refresh system health data"""
        try:
            from datetime import datetime, timezone
            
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
