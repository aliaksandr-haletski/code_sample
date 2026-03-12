from fastapi import APIRouter

from server.user.api.v1.endpoints.google_auth import router as google_auth_router
from server.user.api.v1.endpoints.user import router as user_router
from server.user.api.v1.endpoints.student_mentor import router as student_mentor_router
from server.user.api.v1.endpoints.mentor_request import router as mentor_request_router
from server.user.api.v1.endpoints.mentoring_request import router as mentoring_request_router
from server.user.api.v1.endpoints.reader_settings import router as reader_settings_router
from server.user.api.v1.endpoints.user_activity import router as user_activity_router
from server.user.api.v1.endpoints.session_stats import router as session_stats_router
from server.user.api.v1.endpoints.system_stats import router as system_stats_router
from server.user.api.v1.endpoints.retention_stats import router as retention_stats_router
from server.user.api.v1.endpoints.admin_sessions import router as admin_sessions_router
from server.user.api.v1.endpoints.daily_surveys import router as daily_surveys_router
from server.user.api.v1.endpoints.weekly_surveys import router as weekly_surveys_router
from server.user.api.v1.endpoints.notifications import router as notifications_router
from server.user.api.v1.endpoints.bug_reports import router as bug_reports_router

router_v1 = APIRouter(prefix="/v1")

router_v1.include_router(student_mentor_router, prefix="/mentors/student-mentors", tags=["Student Mentors"])
router_v1.include_router(mentor_request_router, prefix="/mentors/mentor-requests", tags=["Mentor Requests"])
router_v1.include_router(mentoring_request_router, prefix="/mentoring-requests", tags=["Mentoring Requests"])
router_v1.include_router(user_router, prefix="/user", tags=["User"])
router_v1.include_router(google_auth_router, prefix="/google", tags=["Google Authentication"])
router_v1.include_router(reader_settings_router, prefix="/reader-settings", tags=["Reader Settings"])
router_v1.include_router(user_activity_router, prefix="/user-activity", tags=["User Activity"])
router_v1.include_router(session_stats_router, prefix="/session-stats", tags=["Session Statistics"])
router_v1.include_router(system_stats_router, prefix="/system-stats", tags=["System Statistics"])
router_v1.include_router(retention_stats_router, prefix="/retention-stats", tags=["User Retention"])
router_v1.include_router(admin_sessions_router, prefix="/admin/sessions", tags=["Admin Sessions"])
router_v1.include_router(daily_surveys_router, prefix="/daily-surveys", tags=["Daily Surveys"])
router_v1.include_router(weekly_surveys_router, prefix="/weekly-surveys", tags=["Weekly Surveys"])
router_v1.include_router(notifications_router, prefix="/notifications", tags=["Notifications"])
router_v1.include_router(bug_reports_router, prefix="/bug-reports", tags=["Bug Reports"])