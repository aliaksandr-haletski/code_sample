from sqladmin import ModelView
from server.user.models.user import User, StudentMentor


class StudentAdmin(ModelView, model=User):
    name = "Student"
    name_plural = "Students"
    icon = "fa-solid fa-user-graduate"

    can_create = False  # Students are created as regular users
    can_edit = True
    can_delete = False  # Don't allow deletion of students

    # Show only users who are students (have active mentor relationships)
    def get_model_select(self, request):
        return (
            self.session.query(User)
            .join(StudentMentor, User.id == StudentMentor.student_id)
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
        "active_mentors_count",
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
        "active_mentors_count",
        "active_mentors_list",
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
        # No filters for now - simple string filters cause errors
    ]

    def active_mentors_count(self, obj):
        """Get count of active mentors for this student"""
        try:
            if not hasattr(obj, '_mentor_relationships_loaded'):
                return "Unknown"
            return len([rel for rel in obj.mentor_relationships if rel.is_active])
        except:
            return "Error"
    
    def active_mentors_list(self, obj):
        """Get list of active mentors for this student"""
        try:
            if not hasattr(obj, '_mentor_relationships_loaded'):
                return "Unknown"
            mentors = [rel.mentor for rel in obj.mentor_relationships if rel.is_active]
            return ", ".join([f"{m.first_name} {m.last_name}" for m in mentors]) if mentors else "No active mentors"
        except:
            return "Error"

    def is_visible(self, request):
        return True

    def is_accessible(self, request):
        return True
