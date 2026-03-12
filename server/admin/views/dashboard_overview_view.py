from datetime import timezone
from sqladmin import BaseView, expose
from starlette.requests import Request
from server.user.models.user import User, MentorRequest, StudentMentor
from server.book.models.book import Book, Chapter, Translation, Verse, VerseMapper, BookMapper, Question, Message
from server.core.postgres.setup_db import async_session
from server.user.enums.user_enums import MentorRequestStatusEnum
from sqlalchemy import select, func


class DashboardOverviewView(BaseView):
    name = "Overview"
    icon = "fa-solid fa-tachometer-alt"

    @expose("/dashboard/overview", methods=["GET"])
    async def overview(self, request: Request):
        """Overview subpage with key metrics"""
        
        async with async_session() as session:
            # Basic counts
            users_count = await session.scalar(select(func.count(User.id)))
            books_count = await session.scalar(select(func.count(Book.id)))
            chapters_count = await session.scalar(select(func.count(Chapter.id)))
            translations_count = await session.scalar(select(func.count(Translation.id)))
            verses_count = await session.scalar(select(func.count(Verse.id)))
            verse_mappers_count = await session.scalar(select(func.count(VerseMapper.id)))
            book_mappers_count = await session.scalar(select(func.count(BookMapper.id)))
            questions_count = await session.scalar(select(func.count(Question.id)))
            messages_count = await session.scalar(select(func.count(Message.id)))
            
            # User verification stats
            users_verified_count = await session.scalar(
                select(func.count(User.id)).where(User.is_email_verified == True)
            )
            
            # Mentor system stats
            mentor_requests_count = await session.scalar(select(func.count(MentorRequest.id)))
            pending_requests_count = await session.scalar(
                select(func.count(MentorRequest.id)).where(MentorRequest.status == MentorRequestStatusEnum.pending)
            )
            active_relationships_count = await session.scalar(select(func.count(StudentMentor.id)))
            
            # Unique mentors and students
            unique_mentors_count = await session.scalar(
                select(func.count(func.distinct(StudentMentor.mentor_id)))
            )
            unique_students_count = await session.scalar(
                select(func.count(func.distinct(StudentMentor.student_id)))
            )
        
        context = {
            "request": request,
            "users_count": users_count or 0,
            "books_count": books_count or 0,
            "chapters_count": chapters_count or 0,
            "translations_count": translations_count or 0,
            "verses_count": verses_count or 0,
            "verse_mappers_count": verse_mappers_count or 0,
            "book_mappers_count": book_mappers_count or 0,
            "questions_count": questions_count or 0,
            "messages_count": messages_count or 0,
            "users_verified_count": users_verified_count or 0,
            "mentor_requests_count": mentor_requests_count or 0,
            "pending_requests_count": pending_requests_count or 0,
            "active_relationships_count": active_relationships_count or 0,
            "unique_mentors_count": unique_mentors_count or 0,
            "unique_students_count": unique_students_count or 0,
        }
        
        return await self.templates.TemplateResponse(request, "sqladmin/overview.html", context)
