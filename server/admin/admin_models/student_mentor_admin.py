from sqladmin import ModelView
from server.user.models.user import StudentMentor, User
from sqlalchemy.orm import selectinload


class StudentMentorAdmin(ModelView, model=StudentMentor):
    name = "Student Mentor"
    name_plural = "Student Mentors"
    icon = "fa-solid fa-users"

    can_create = True
    can_edit = True
    can_delete = True

    column_list = [
        StudentMentor.id,
        StudentMentor.student,
        StudentMentor.mentor,
        StudentMentor.is_active,
        StudentMentor.created_at,
        StudentMentor.updated_on
    ]
    column_details_list = [
        StudentMentor.id,
        StudentMentor.student,
        StudentMentor.mentor,
        StudentMentor.is_active,
        StudentMentor.notes,
        StudentMentor.created_at,
        StudentMentor.updated_on
    ]
    column_searchable_list = [
        StudentMentor.notes,
        StudentMentor.student,
        StudentMentor.mentor,
    ]
    column_filters = [
        # No filters for now - simple string filters cause errors
    ]

    def student_name(self, obj):
        """Get student full name"""
        if obj.student:
            return f"{obj.student.first_name} {obj.student.last_name}"
        return f"User {obj.student_id}"
    
    def mentor_name(self, obj):
        """Get mentor full name"""
        if obj.mentor:
            return f"{obj.mentor.first_name} {obj.mentor.last_name}"
        return f"User {obj.mentor_id}"

    def format_student_name(self, obj):
        """Format student name for display"""
        if hasattr(obj, 'student') and obj.student:
            return f"{obj.student.first_name} {obj.student.last_name}"
        return f"User {obj.student_id}"

    def format_mentor_name(self, obj):
        """Format mentor name for display"""
        if hasattr(obj, 'mentor') and obj.mentor:
            return f"{obj.mentor.first_name} {obj.mentor.last_name}"
        return f"User {obj.mentor_id}"

    def is_visible(self, request):
        return True

    def is_accessible(self, request):
        return True

    async def get_model_objects(self, request):
        """Override to include related objects"""
        return (
            self.session.query(StudentMentor)
            .options(
                selectinload(StudentMentor.student),
                selectinload(StudentMentor.mentor)
            )
        )

    # Configure column formatters
    column_formatters = {
        "student_name": format_student_name,
        "mentor_name": format_mentor_name
    } 