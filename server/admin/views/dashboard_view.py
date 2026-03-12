from datetime import timezone
from sqladmin import BaseView, expose
from starlette.requests import Request
from server.user.models.user import User, MentorRequest, StudentMentor
from server.book.models.book import Book
from server.core.postgres.setup_db import async_session
from sqlalchemy import select, func


class DashboardView(BaseView):
    name = "Dashboard"
    icon = "fa-solid fa-chart-line"

    @expose("/dashboard", methods=["GET"])
    async def dashboard(self, request: Request):
        """Main dashboard navigation page"""
        
        # Quick stats for overview
        async with async_session() as session:
            users_count = await session.scalar(select(func.count(User.id)))
            books_count = await session.scalar(select(func.count(Book.id)))
            mentor_requests_count = await session.scalar(select(func.count(MentorRequest.id)))
            active_relationships_count = await session.scalar(select(func.count(StudentMentor.id)))
        
        context = {
            "request": request,
            "users_count": users_count or 0,
            "books_count": books_count or 0,
            "mentor_requests_count": mentor_requests_count or 0,
            "active_relationships_count": active_relationships_count or 0,
        }
        
        return await self.templates.TemplateResponse(request, "sqladmin/dashboard_navigation.html", context)

