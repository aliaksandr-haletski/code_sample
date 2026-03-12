import json
import os
import sentry_sdk
from contextlib import asynccontextmanager

import firebase_admin
from starlette.responses import RedirectResponse
import uvicorn
from importlib.metadata import version as _version
from fastapi import FastAPI, Request
from fastapi.middleware import Middleware
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.base import BaseHTTPMiddleware
from firebase_admin import credentials
from sqladmin import Admin

from server.admin.admin_auth import authentication_backend
from server.admin.views.dashboard_view import DashboardView
from server.admin.views.dashboard_overview_view import DashboardOverviewView
from server.admin.views.dashboard_user_analytics_view import DashboardUserAnalyticsView
from server.admin.views.dashboard_content_analytics_view import DashboardContentAnalyticsView
from server.admin.views.dashboard_system_health_view import DashboardSystemHealthView
from server.admin.views.api_view import ApiView
from fastapi import APIRouter
from server.apns_notification.api.router import router as apns_notification_router
from server.config import FirebaseSettings, Settings
from server.core.postgres.setup_db import engine
from server.firebase_notification.api.router import (
    router as firebase_notification_router,
)
from server.healthcheck import router as healthcheck_router
from server.payment.api.router import router as payment_router
from server.user.api.router import router as user_router
from server.book.api.v1.router import router_v1 as book_router
from server.admin.endpoints.book_cover_upload import router as book_cover_upload_router

"""Add any models you want to display in Admin panel"""
from server.admin.admin_models.background_task_admin import BackgroundTaskAdmin
from server.admin.admin_models.book_admin import BookAdmin
from server.admin.admin_models.chapter_admin import ChapterAdmin
from server.admin.admin_models.verse_admin import VerseAdmin
from server.admin.admin_models.verse_mapper_admin import VerseMapperAdmin
from server.admin.admin_models.book_mapper_admin import BookMapperAdmin
from server.admin.admin_models.book_mark_admin import BookMarkAdmin
from server.admin.admin_models.phrase_admin import PhraseAdmin
from server.admin.admin_models.user_admin import UserAdmin
from server.admin.admin_models.language_admin import LanguageAdmin
from server.admin.admin_models.translation_admin import TranslationAdmin
from server.admin.admin_models.question_admin import QuestionAdmin
from server.admin.admin_models.message_admin import MessageAdmin
from server.admin.admin_models.homework_admin import HomeworkAdmin
from server.admin.admin_models.homework_file_admin import HomeworkFileAdmin
from server.admin.admin_models.mentor_request_admin import MentorRequestAdmin
from server.admin.admin_models.mentoring_request_admin import MentoringRequestAdmin
from server.admin.admin_models.student_mentor_admin import StudentMentorAdmin
from server.admin.admin_models.reading_progress_admin import ReadingProgressAdmin
from server.admin.admin_models.chapter_progress_admin import ChapterProgressAdmin
from server.admin.admin_models.reader_settings_admin import ReaderSettingsAdmin
from server.admin.admin_models.user_session_admin import UserSessionAdmin
from server.admin.admin_models.session_stats_admin import SessionDailyStatsAdmin
from server.admin.admin_models.retention_stats_admin import UserRetentionStatsAdmin
from server.admin.admin_models.survey_question_template_admin import SurveyQuestionTemplateAdmin
from server.admin.admin_models.survey_question_admin import SurveyQuestionAdmin
from server.admin.admin_models.survey_response_admin import SurveyResponseAdmin
from server.admin.admin_models.weekly_survey_admin import WeeklySurveyAdmin
from server.admin.admin_models.daily_survey_admin import DailySurveyAdmin
from server.admin.admin_models.bug_report_admin import BugReportAdmin
from fastapi_pagination import add_pagination

admin_models = [
    BackgroundTaskAdmin,
    UserAdmin,
    MentorRequestAdmin,
    MentoringRequestAdmin,
    StudentMentorAdmin,
    BookAdmin,
    BookMapperAdmin,
    BookMarkAdmin,
    ChapterAdmin,
    VerseAdmin,
    VerseMapperAdmin,
    PhraseAdmin,
    LanguageAdmin,
    TranslationAdmin,
    QuestionAdmin,
    MessageAdmin,
    HomeworkAdmin,
    HomeworkFileAdmin,
    ReadingProgressAdmin,
    ChapterProgressAdmin,
    ReaderSettingsAdmin,
    UserSessionAdmin,
    SessionDailyStatsAdmin,
    UserRetentionStatsAdmin,
    SurveyQuestionTemplateAdmin,
    SurveyQuestionAdmin,
    SurveyResponseAdmin,
    WeeklySurveyAdmin,
    DailySurveyAdmin,
    BugReportAdmin,
    # PhraseMapperAdmin,
    # APNSAdmin,
    # FirebaseAdmin,
    # PaymentAdmin,
    # ReturnAdmin,
    # PriceAdmin,
]

api_prefix = "/api"

settings = Settings()

allow_origins = settings.ALLOWED_ORIGINS.replace(" ", "").split(",")

middlewares = [
    Middleware(
        CORSMiddleware,
        allow_origins=allow_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    ),
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize Firebase
    try:
        cred = credentials.Certificate(FirebaseSettings().FIREBASE_CREDENTIALS_PATH)
        firebase_admin.initialize_app(cred)
    except FileNotFoundError:
        print("Firebase credentials file not found.")
    except json.JSONDecodeError:
        print("Invalid JSON format in Firebase credentials file.")
    yield

sentry_sdk.init(dsn=settings.SENTRY_DSN, send_default_pii=True,)


class ForceHttpsMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if request.headers.get("x-forwarded-proto", "http") == "https":
            request.scope["scheme"] = "https"
        response = await call_next(request)
        return response

try:
    __version__ = _version("study-platform")
except Exception as e:
    print(e)
    __version__ = "0.1.0"

# Init App
app = FastAPI(
    title=settings.PROJECT_NAME,
    description=settings.PROJECT_DESCRIPTION,
    version=__version__,
    contact={
        "name": settings.CONTACT_NAME,
        "email": settings.CONTACT_EMAIL,
    },
    middleware=middlewares,
    openapi_url="/api/openapi.json",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    lifespan=lifespan,
)
add_pagination(app)

app.add_middleware(ForceHttpsMiddleware)

admin = Admin(
    app,
    engine,
    authentication_backend=authentication_backend,
    templates_dir="server/templates")

admin.add_base_view(DashboardView)
admin.add_base_view(DashboardOverviewView)
admin.add_base_view(DashboardUserAnalyticsView)
admin.add_base_view(DashboardContentAnalyticsView)
admin.add_base_view(DashboardSystemHealthView)
admin.add_base_view(ApiView)

# Create API router for admin endpoints
admin_api_router = APIRouter(prefix="/api", tags=["admin-api"])

# Include interlinear verse endpoint
from server.admin.endpoints.interlinear_verse import router as interlinear_router
admin_api_router.include_router(interlinear_router, prefix="/admin")

@admin_api_router.post("/recalculate-session-stats")
async def recalculate_session_stats():
    """Recalculate session statistics for the last 30 days"""
    try:
        from server.core.celery.tasks import calculate_session_daily_stats_last_30_days
        
        # Start the background task
        task = calculate_session_daily_stats_last_30_days.delay()
        
        return {
            "success": True,
            "message": "Session statistics recalculation started",
            "task_id": task.id
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"Error starting recalculation: {str(e)}"
        }

@admin_api_router.post("/recalculate-retention-stats")
async def recalculate_retention_stats():
    """Recalculate retention statistics for the last 30 days"""
    try:
        from server.core.celery.tasks import calculate_user_retention_daily
        
        # Start the background task
        task = calculate_user_retention_daily.delay()
        
        return {
            "success": True,
            "message": "Retention statistics recalculation started",
            "task_id": task.id
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"Error starting recalculation: {str(e)}"
        }

@admin_api_router.post("/system-refresh")
async def system_refresh():
    """Refresh system health data"""
    try:
        from datetime import datetime, timezone
        
        return {
            "success": True,
            "message": "System health data refreshed",
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"Error refreshing system data: {str(e)}"
        }

# Include the admin API router
app.include_router(admin_api_router)

for model in admin_models:
    if model:
        admin.add_view(model)

# app.add_middleware(SessionMiddleware, secret_key=google_auth_settings.SECRET_KEY)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
# templates_path = os.path.abspath("server/templates")
templates = Jinja2Templates(directory=TEMPLATES_DIR)


app.include_router(healthcheck_router, prefix=api_prefix)
app.include_router(user_router, prefix=api_prefix)
app.include_router(payment_router, prefix=api_prefix)
app.include_router(firebase_notification_router, prefix=api_prefix)
app.include_router(apns_notification_router, prefix=api_prefix)
app.include_router(book_router, prefix=api_prefix)
app.include_router(book_cover_upload_router, prefix="/api/admin")


@app.get("/")
async def docs_redirect():
    return RedirectResponse(url='/api/docs')


# Entrypoint
if __name__ == "__main__":
    uvicorn.run("server.main:app", reload=True, host="0.0.0.0", port=8000, proxy_headers=True)
