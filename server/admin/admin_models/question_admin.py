from sqladmin import ModelView
from sqladmin.filters import StaticValuesFilter
from starlette.requests import Request
from sqlalchemy.ext.asyncio import AsyncSession
from server.book.models.book import Question
from server.user.models.user import User, StudentMentor
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from server.core.postgres.setup_db import async_session
from server.book.enums.book_enums import QuestionStatusEnum


class QuestionAdmin(ModelView, model=Question):
    name = "Question"
    name_plural = "Questions"
    icon = "fa-solid fa-question-circle"

    can_create = True
    can_edit = True
    can_delete = True

    column_list = [
        Question.id,
        Question.title,
        "verse",
        "verse.chapter",
        "student",
        "mentor",
        Question.status,
        Question.created_at,
    ]
    column_details_list = [
        Question.id,
        Question.title,
        Question.description,
        "verse",
        "verse.chapter",
        "student",
        "mentor",
        Question.status,
        "messages",
        Question.created_at,
        Question.updated_on,
    ]
    column_searchable_list = [
        Question.id,
        Question.title,
        Question.description,
        Question.status,
        Question.created_at,
    ]
    column_filters = [
        StaticValuesFilter(Question.status, title="Question Status", values=[
            ("in_discussion", "In Discussion"),
            ("done", "Done")
        ]),
    ]
    column_sortable_list = [
        Question.id,
        Question.title,
        Question.status,
        Question.created_at,
    ]


    form_excluded_columns = ["messages"]  # Exclude relations from form

    def is_visible(self, request: Request) -> bool:
        return True

    def is_accessible(self, request: Request) -> bool:
        return True

    form_ajax_refs = {
        "verse": {"fields": ["id", "name", "text"], "page_size": 20},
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
        # as SQLAdmin might not support async choices directly
        return []

    def scaffold_form(self, *args, **kwargs):
        """Override scaffold_form to add custom validation"""
        form = super().scaffold_form(*args, **kwargs)
        
        # Add custom validation for student field
        if hasattr(form, 'student_id'):
            def validate_student(form, field):
                if field.data:
                    # This validation will be handled in insert_model/update_model
                    pass
            form.student_id.validators.append(validate_student)
        
        return form

    async def insert_model(self, request: Request, data: dict) -> Question:
        """Override insert_model to validate student has mentor and mentor is valid"""
        # Check if student_id and mentor_id are provided
        student_id = data.get("student_id")
        mentor_id = data.get("mentor_id")
        
        if student_id and mentor_id:
            async with async_session() as session:
                # Check if student exists and has active mentor relationship with the specified mentor
                result = await session.execute(
                    select(StudentMentor)
                    .where(StudentMentor.student_id == student_id)
                    .where(StudentMentor.mentor_id == mentor_id)
                    .where(StudentMentor.is_active == True)
                )
                relationship = result.scalar_one_or_none()
                
                if not relationship:
                    student = await session.get(User, student_id)
                    mentor = await session.get(User, mentor_id)
                    student_name = f"{student.first_name} {student.last_name}" if student else f"ID {student_id}"
                    mentor_name = f"{mentor.first_name} {mentor.last_name}" if mentor else f"ID {mentor_id}"
                    raise ValueError(
                        f"Invalid mentor assignment. User '{student_name}' does not have an active relationship "
                        f"with mentor '{mentor_name}'. Please ensure the mentor is assigned to this student."
                    )
        
        return await super().insert_model(request, data)

    async def update_model(self, request: Request, pk: int, data: dict) -> Question:
        """Override update_model to validate student has mentor and mentor is valid"""
        # Check if student_id and mentor_id are provided
        student_id = data.get("student_id")
        mentor_id = data.get("mentor_id")
        
        if student_id and mentor_id:
            async with async_session() as session:
                # Check if student exists and has active mentor relationship with the specified mentor
                result = await session.execute(
                    select(StudentMentor)
                    .where(StudentMentor.student_id == student_id)
                    .where(StudentMentor.mentor_id == mentor_id)
                    .where(StudentMentor.is_active == True)
                )
                relationship = result.scalar_one_or_none()
                
                if not relationship:
                    student = await session.get(User, student_id)
                    mentor = await session.get(User, mentor_id)
                    student_name = f"{student.first_name} {student.last_name}" if student else f"ID {student_id}"
                    mentor_name = f"{mentor.first_name} {mentor.last_name}" if mentor else f"ID {mentor_id}"
                    raise ValueError(
                        f"Invalid mentor assignment. User '{student_name}' does not have an active relationship "
                        f"with mentor '{mentor_name}'. Please ensure the mentor is assigned to this student."
                    )
        
        return await super().update_model(request, pk, data)

    async def get_model_objects(self, request):
        """Override to include related objects"""
        return (
            self.session.query(Question)
            .options(
                selectinload(Question.verse),
                selectinload(Question.student),
                selectinload(Question.mentor)
            )
        ) 
