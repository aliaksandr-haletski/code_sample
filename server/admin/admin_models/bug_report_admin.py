from sqladmin import ModelView, action
from sqladmin.filters import ForeignKeyFilter, StaticValuesFilter
from starlette.requests import Request
from starlette.responses import RedirectResponse
from markupsafe import Markup

from server.user.models.user import BugReport
from server.book.models.book import Book, Chapter, Verse
from server.user.models.user import User
from server.user.enums.user_enums import BugReportStatusEnum, BugReportSeverityEnum
from server.core.postgres.setup_db import async_session


class BugReportAdmin(ModelView, model=BugReport):
    name = "Bug Report"
    name_plural = "Bug Reports"
    icon = "fa-solid fa-bug"

    can_create = True
    can_edit = True
    can_delete = True

    column_list = [
        BugReport.id,
        BugReport.status,
        BugReport.severity,
        BugReport.description,
        "user",
        "book",
        "chapter",
        "verse",
        BugReport.created_at,
        BugReport.updated_on,
    ]
    
    column_details_list = [
        BugReport.id,
        BugReport.status,
        BugReport.severity,
        BugReport.description,
        "user",
        "book",
        "chapter",
        "verse",
        BugReport.created_at,
        BugReport.updated_on,
    ]
    
    column_searchable_list = [
        BugReport.id,
        BugReport.description,
    ]
    
    column_filters = [
        StaticValuesFilter(
            BugReport.status,
            title="Status",
            values=[
                (BugReportStatusEnum.created.value, "Created"),
                (BugReportStatusEnum.ready.value, "Ready")
            ]
        ),
        StaticValuesFilter(
            BugReport.severity,
            title="Severity",
            values=[
                (BugReportSeverityEnum.low.value, "Low"),
                (BugReportSeverityEnum.medium.value, "Medium"),
                (BugReportSeverityEnum.high.value, "High"),
                (BugReportSeverityEnum.critical.value, "Critical")
            ]
        ),
        ForeignKeyFilter(
            BugReport.book_id,
            foreign_display_field="name",
            foreign_model=Book,
            title="Book"
        )
    ]

    can_filter = True

    # Custom formatter for status with colors
    @staticmethod
    def format_status(model, attribute: str) -> Markup:
        """Format status with color coding"""
        status_value = getattr(model, attribute)
        # Handle both enum objects and string values
        if hasattr(status_value, 'value'):
            status_value = status_value.value
        
        if status_value == BugReportStatusEnum.created.value:
            color = "red"
            emoji = "🔴"
        elif status_value == BugReportStatusEnum.ready.value:
            color = "green"
            emoji = "🟢"
        else:
            color = "gray"
            emoji = "⚪"
        
        status_display = status_value.title() if isinstance(status_value, str) else str(status_value)
        html = f'<span style="color: {color};">{emoji} {status_display}</span>'
        return Markup(html)
    
    # Custom formatter for severity with colors
    @staticmethod
    def format_severity(model, attribute: str) -> Markup:
        """Format severity with color coding"""
        severity_value = getattr(model, attribute)
        # Handle both enum objects and string values
        if hasattr(severity_value, 'value'):
            severity_value = severity_value.value
        
        if severity_value == BugReportSeverityEnum.low.value:
            color = "blue"
            emoji = "🔵"
        elif severity_value == BugReportSeverityEnum.medium.value:
            color = "orange"
            emoji = "🟠"
        elif severity_value == BugReportSeverityEnum.high.value:
            color = "red"
            emoji = "🔴"
        elif severity_value == BugReportSeverityEnum.critical.value:
            color = "darkred"
            emoji = "⛔"
        else:
            color = "gray"
            emoji = "⚪"
        
        severity_display = severity_value.title() if isinstance(severity_value, str) else str(severity_value)
        html = f'<span style="color: {color}; font-weight: bold;">{emoji} {severity_display}</span>'
        return Markup(html)
    
    column_formatters = {
        BugReport.status: lambda m, a: BugReportAdmin.format_status(m, a),
        BugReport.severity: lambda m, a: BugReportAdmin.format_severity(m, a),
    }

    def is_visible(self, request: Request) -> bool:
        return True

    def is_accessible(self, request: Request) -> bool:
        return True

    @action(
        name="mark_as_done",
        label="Mark as Done",
        confirmation_message="Are you sure you want to mark this bug report as done?",
        add_in_detail=True,
        add_in_list=True,
    )
    async def mark_as_done(self, request: Request) -> RedirectResponse:
        """Action to mark bug report as done (ready)"""
        pks = request.query_params.get("pks")
        if not pks:
            referer = request.headers.get("Referer")
            if referer:
                return RedirectResponse(referer)
            else:
                return RedirectResponse(request.url_for("admin:list", identity=self.identity))
        
        try:
            bug_report_id = int(pks.split(",")[0]) if pks else None
            if not bug_report_id:
                raise ValueError("Invalid bug report ID")
        except (ValueError, IndexError):
            referer = request.headers.get("Referer")
            if referer:
                return RedirectResponse(referer)
            else:
                return RedirectResponse(request.url_for("admin:list", identity=self.identity))
        
        try:
            async with async_session() as session:
                # Get the bug report
                from sqlalchemy import select
                result = await session.execute(
                    select(BugReport).where(BugReport.id == bug_report_id)
                )
                bug_report = result.scalar_one_or_none()
                
                if not bug_report:
                    referer = request.headers.get("Referer")
                    if referer:
                        return RedirectResponse(referer)
                    else:
                        return RedirectResponse(request.url_for("admin:list", identity=self.identity))
                
                # Update status to ready
                bug_report.status = BugReportStatusEnum.ready.value
                await session.commit()
                await session.refresh(bug_report)
        except Exception as e:
            # Log error but don't crash
            referer = request.headers.get("Referer")
            if referer:
                return RedirectResponse(referer)
            else:
                return RedirectResponse(request.url_for("admin:list", identity=self.identity))
        
        # Redirect back to detail page
        referer = request.headers.get("Referer")
        if referer:
            return RedirectResponse(referer)
        else:
            return RedirectResponse(request.url_for("admin:detail", identity=self.identity, pk=bug_report_id))

