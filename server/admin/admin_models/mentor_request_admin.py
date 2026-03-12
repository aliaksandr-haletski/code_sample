from sqladmin import ModelView
from server.user.models.user import MentorRequest, User
from server.user.enums.user_enums import MentorRequestStatusEnum
from sqlalchemy.orm import selectinload


class MentorRequestAdmin(ModelView, model=MentorRequest):
    name = "Mentor Request"
    name_plural = "Mentor Requests"
    icon = "fa-solid fa-user-graduate"

    can_create = True
    can_edit = True
    can_delete = True

    column_list = [
        MentorRequest.id,
        MentorRequest.title,
        "description",
        MentorRequest.student,
        MentorRequest.mentor,
        "status_formatted",
        MentorRequest.created_at,
        MentorRequest.updated_on
    ]
    column_details_list = [
        MentorRequest.id,
        MentorRequest.uid,
        MentorRequest.title,
        MentorRequest.description,
        MentorRequest.student,
        MentorRequest.mentor,
        MentorRequest.status,
        MentorRequest.created_at,
        MentorRequest.updated_on
    ]
    column_searchable_list = [
        MentorRequest.title,
        MentorRequest.description,
        MentorRequest.status,
        MentorRequest.student,
        MentorRequest.mentor,
    ]
    column_filters = [
        # No filters for now - simple string filters cause errors
    ]
    column_sortable_list = [
        MentorRequest.id,
        MentorRequest.title,
        MentorRequest.status,
        MentorRequest.created_at,
        MentorRequest.updated_on
    ]

    def format_description_preview(model, attribute: str) -> str:
        """Format description preview for display"""
        # Get the description field from the model
        description = getattr(model, 'description', None)
        if description:
            return description[:30] + "..." if len(description) > 30 else description
        return "No description"
    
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
    
    def status_formatted(self, obj):
        """Format status with emoji indicators"""
        # Handle both enum objects and string values
        status_value = obj.status.value if hasattr(obj.status, 'value') else obj.status
        
        status_indicators = {
            "pending": "⏳ Pending",
            "accepted": "✅ Accepted", 
            "rejected": "❌ Rejected",
            "completed": "🎯 Completed"
        }
        return status_indicators.get(status_value, f"❓ {status_value.title()}")
    
    def status_formatted_html(self, obj):
        """Format status with HTML color indicators"""
        status_colors = {
            "pending": "orange",
            "accepted": "green", 
            "rejected": "red",
            "completed": "blue"
        }
        color = status_colors.get(obj.status, "gray")
        return f'<span style="color: {color}; font-weight: bold;">{obj.status.title()}</span>'
    
    def format_status(self, request, model, name):
        """Format status field in details view"""
        status_value = getattr(model, name)
        if hasattr(status_value, 'value'):
            status_value = status_value.value
        
        status_indicators = {
            "pending": "⏳ Pending",
            "accepted": "✅ Accepted", 
            "rejected": "❌ Rejected",
            "completed": "🎯 Completed"
        }
        return status_indicators.get(status_value, f"❓ {status_value.title()}")

    def is_visible(self, request):
        return True

    def is_accessible(self, request):
        return True
    
    # Configure form choices for status field
    form_choices = {
        "status": [
            (MentorRequestStatusEnum.pending.value, "Pending"),
            (MentorRequestStatusEnum.accepted.value, "Accepted"),
            (MentorRequestStatusEnum.rejected.value, "Rejected"),
            (MentorRequestStatusEnum.completed.value, "Completed"),
        ]
    }
    
    # Configure AJAX references for foreign key fields
    form_ajax_refs = {
        "student": {"fields": ["id", "email", "first_name", "last_name"], "page_size": 20},
        "mentor": {"fields": ["id", "email", "first_name", "last_name"], "page_size": 20},
    }
    
    # Exclude auto-generated fields from form
    form_excluded_columns = ["uid", "created_at", "updated_on"]
    
    # Configure column formatters
    column_formatters = {
        MentorRequest.status: format_status,
        "student_name": format_student_name,
        "mentor_name": format_mentor_name,
        "description": format_description_preview
    }

    async def get_model_objects(self, request):
        """Override to include related objects"""
        return (
            self.session.query(MentorRequest)
            .options(
                selectinload(MentorRequest.student),
                selectinload(MentorRequest.mentor)
            )
        )
    
 