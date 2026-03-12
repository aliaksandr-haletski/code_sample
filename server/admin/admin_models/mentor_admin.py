from sqladmin import ModelView, filters
from server.user.models.user import User, StudentMentor


class MentorAdmin(ModelView, model=User):
    name = "Mentor"
    name_plural = "Mentors"
    icon = "fa-solid fa-chalkboard-teacher"

    can_create = False  # Mentors are created as regular users
    can_edit = True
    can_delete = False  # Don't allow deletion of mentors

    # Show only users who are mentors (have active student relationships)
    def get_model_select(self, request):
        return (
            self.session.query(User)
            .join(StudentMentor, User.id == StudentMentor.mentor_id)
            .filter(StudentMentor.is_active == True)
            .distinct()
        )

    column_list = [
        User.id,
        User.email,
        User.first_name,
        User.last_name,
        User.phone,
        User.active,
        User.is_email_verified,
        "active_students_count",
        User.created_at,
        User.updated_on
    ]
    column_details_list = [
        User.id,
        User.email,
        User.first_name,
        User.last_name,
        User.phone,
        User.active,
        User.is_email_verified,
        "active_students_count",
        "active_students_list",
        User.created_at,
        User.updated_on
    ]
    column_searchable_list = [
        User.email,
        User.first_name,
        User.last_name,
        User.phone
    ]
    column_filters = [
        filters.BooleanFilter(User.active),
        filters.BooleanFilter(User.is_email_verified),
        filters.BooleanFilter(User.created_at),
        filters.BooleanFilter(User.updated_on)
    ]

    def active_students_count(self, obj):
        """Get count of active students for this mentor"""
        try:
            if not hasattr(obj, '_student_relationships_loaded'):
                return "Unknown"
            return len([rel for rel in obj.student_relationships if rel.is_active])
        except:
            return "Error"
    
    def active_students_list(self, obj):
        """Get list of active students for this mentor"""
        try:
            if not hasattr(obj, '_student_relationships_loaded'):
                return "Unknown"
            students = [rel.student for rel in obj.student_relationships if rel.is_active]
            return ", ".join([f"{s.first_name} {s.last_name}" for s in students]) if students else "No active students"
        except:
            return "Error"

    def is_visible(self, request):
        return True

    def is_accessible(self, request):
        return True
