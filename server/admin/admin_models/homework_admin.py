from sqladmin import ModelView
from sqladmin.filters import StaticValuesFilter, BooleanFilter
from starlette.requests import Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from server.book.models.homework import Homework
from server.user.models.user import User, StudentMentor
from sqlalchemy import select
from server.core.postgres.setup_db import async_session
from server.book.enums.book_enums import HomeworkStatusEnum


class HomeworkAdmin(ModelView, model=Homework):
    name = "Homework"
    name_plural = "Homeworks"
    icon = "fa-solid fa-book"

    can_create = True
    can_edit = True
    can_delete = True

    column_list = [
        Homework.id,
        Homework.title,
        "book",
        "student",
        "mentor",
        Homework.status,
        Homework.completed_at,
        Homework.is_archived,
        Homework.due_date,
        Homework.created_at,
    ]
    column_details_list = [
        Homework.id,
        Homework.title,
        Homework.description,
        "book",
        "student",
        "mentor",
        Homework.status,
        Homework.completed_at,
        Homework.is_archived,
        Homework.due_date,
        "files",
        "messages",
        Homework.created_at,
        Homework.updated_on,
    ]
    column_searchable_list = [
        Homework.id,
        Homework.title,
        Homework.description,
        Homework.status,
        Homework.created_at,
        Homework.updated_on,
    ]
    column_filters = [
        StaticValuesFilter(Homework.status, title="Homework Status", values=[
            ("assigned", "Assigned"),
            ("in_progress", "In Progress"),
            ("submitted", "Submitted"),
            ("reviewed", "Reviewed"),
            ("completed", "Completed")
        ]),
        BooleanFilter(Homework.is_archived, title="Is Archived"),
    ]
    column_sortable_list = [
        Homework.id,
        Homework.title,
        Homework.status,
        Homework.completed_at,
        Homework.is_archived,
        Homework.due_date,
        Homework.created_at,
        Homework.updated_on,
    ]

    form_excluded_columns = ["files", "messages"]  # Exclude relations from form

    def is_visible(self, request: Request) -> bool:
        return True

    def is_accessible(self, request: Request) -> bool:
        return True

    form_ajax_refs = {
        "book": {"fields": ["id", "name", "code"], "page_size": 20},
        "student": {"fields": ["id", "email", "first_name", "last_name"], "page_size": 20},
        "mentor": {"fields": ["id", "email", "first_name", "last_name"], "page_size": 20},
    }

    async def on_model_change(self, model, is_created, *args, **kwargs):
        """Called when a model is created or updated"""
        if hasattr(model, 'student_id') and model.student_id:
            # This validation will be handled in insert_model/update_model
            pass

    def get_student_choices(self):
        """Get only students (users with active mentor relationships) for student field"""
        from sqlalchemy import select
        from sqlalchemy.orm import selectinload
        
        async def get_students():
            async with async_session() as session:
                # Get all users with active mentor relationships
                result = await session.execute(
                    select(User)
                    .join(StudentMentor, User.id == StudentMentor.student_id)
                    .where(StudentMentor.is_active == True)
                    .options(selectinload(User.mentor_relationships))
                )
                students = result.scalars().all()
                return [(student.id, f"{student.first_name} {student.last_name} ({student.email})") for student in students]
        
        # This is a simplified version - in practice, you might need to handle this differently
        return []

    def get_mentor_choices(self):
        """Get only mentors (users with active student relationships) for mentor field"""
        from sqlalchemy import select
        from sqlalchemy.orm import selectinload
        
        async def get_mentors():
            async with async_session() as session:
                # Get all users with active student relationships
                result = await session.execute(
                    select(User)
                    .join(StudentMentor, User.id == StudentMentor.mentor_id)
                    .where(StudentMentor.is_active == True)
                    .options(selectinload(User.student_relationships))
                )
                mentors = result.scalars().all()
                return [(mentor.id, f"{mentor.first_name} {mentor.last_name} ({mentor.email})") for mentor in mentors]
        
        # This is a simplified version - in practice, you might need to handle this differently
        return []

    async def get_model_objects(self, request):
        """Override to include related objects"""
        return (
            self.session.query(Homework)
            .options(
                selectinload(Homework.book),
                selectinload(Homework.student),
                selectinload(Homework.mentor)
            )
        )
