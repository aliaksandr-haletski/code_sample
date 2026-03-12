from sqladmin import ModelView, action
from starlette.requests import Request
from starlette.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from server.user.models.user import MentoringRequest, User
from server.user.enums.user_enums import MentoringRequestStatusEnum


class MentoringRequestAdmin(ModelView, model=MentoringRequest):
    name = "Mentoring Request"
    name_plural = "Mentoring Requests"
    icon = "fa-solid fa-user-graduate"

    can_create = True
    can_edit = True
    can_delete = True

    column_list = [
        MentoringRequest.id,
        MentoringRequest.title,
        "description",
        MentoringRequest.user,
        "user_type",
        "status_formatted",
        MentoringRequest.created_at,
        MentoringRequest.updated_on
    ]
    column_details_list = [
        MentoringRequest.id,
        MentoringRequest.uid,
        MentoringRequest.title,
        MentoringRequest.description,
        MentoringRequest.church_link,
        MentoringRequest.biography,
        MentoringRequest.user,
        "user_type",
        MentoringRequest.status,
        MentoringRequest.admin_notes,
        MentoringRequest.created_at,
        MentoringRequest.updated_on
    ]
    column_searchable_list = [
        MentoringRequest.title,
        MentoringRequest.description,
        MentoringRequest.church_link,
        MentoringRequest.biography,
        MentoringRequest.status,
        MentoringRequest.user
    ]
    column_filters = [
        # No filters for now - simple string filters cause errors
    ]
    column_sortable_list = [
        MentoringRequest.id,
        MentoringRequest.title,
        MentoringRequest.description,
        MentoringRequest.status,
        MentoringRequest.created_at,
        MentoringRequest.updated_on
    ]

    def format_description_preview(model, attribute: str) -> str:
        """Format description preview for display"""
        # Get the description field from the model
        description = getattr(model, 'description', None)
        if description:
            return description[:30] + "..." if len(description) > 30 else description
        return "No description"
    
    def format_user_type(model, attribute: str) -> str:
        """Format user type for display"""
        if hasattr(model, 'user') and model.user:
            return model.user.type_.value if hasattr(model.user.type_, 'value') else model.user.type_
        return "Unknown"
    
    def description_preview(self, obj):
        """Get first 30 characters of description"""
        # obj is the MentoringRequest model instance
        if obj and hasattr(obj, 'description') and obj.description:
            description = obj.description
            return description[:30] + "..." if len(description) > 30 else description
        return "No description"
    
    def user_name(self, obj):
        """Get user full name"""
        if obj.user:
            return f"{obj.user.first_name} {obj.user.last_name}"
        return f"User {obj.user_id}"
    
    def user_type(self, obj):
        """Get user type"""
        if obj.user:
            return obj.user.type_.value if hasattr(obj.user.type_, 'value') else obj.user.type_
        return "Unknown"

    def format_user_name(self, obj):
        """Format user name for display"""
        if hasattr(obj, 'user') and obj.user:
            return f"{obj.user.first_name} {obj.user.last_name}"
        return f"User {obj.user_id}"


    
    def status_formatted(self, obj):
        """Format status with emoji indicators"""
        # Handle both enum objects and string values
        status_value = obj.status.value if hasattr(obj.status, 'value') else obj.status
        
        status_indicators = {
            "pending": "⏳ Pending",
            "approved": "✅ Approved", 
            "rejected": "❌ Rejected",
            "withdrawn": "🚫 Withdrawn"
        }
        return status_indicators.get(status_value, f"❓ {status_value.title()}")
    
    def format_status(self, request, model, name):
        """Format status field in details view"""
        status_value = getattr(model, name)
        if hasattr(status_value, 'value'):
            status_value = status_value.value
        
        status_indicators = {
            "pending": "⏳ Pending",
            "approved": "✅ Approved", 
            "rejected": "❌ Rejected",
            "withdrawn": "🚫 Withdrawn"
        }
        return status_indicators.get(status_value, f"❓ {status_value.title()}")

    def is_visible(self, request: Request) -> bool:
        return True

    def is_accessible(self, request: Request) -> bool:
        return True

    @action(
        name="approve_request",
        label="Approve request",
        confirmation_message="Are you sure you want to approve this request? This will change user type to mentor.",
        add_in_detail=True,
        add_in_list=True,
    )
    async def approve_request(self, request: Request):
        from server.user.enums.user_enums import UserTypeEnum
        
        pks = request.query_params.get("pks", "").split(",")
        if pks:
            for pk in pks:
                # Update request status
                await self.update_model(request, pk, {"status": MentoringRequestStatusEnum.approved})
                
                # Get the request to find the user
                async with self.session as session:
                    from server.user.models.user import MentoringRequest
                    result = await session.execute(
                        select(MentoringRequest).where(MentoringRequest.id == int(pk))
                    )
                    mentoring_request = result.scalar_one_or_none()
                    
                    if mentoring_request and mentoring_request.user:
                        # Update user type to mentor
                        mentoring_request.user.type_ = UserTypeEnum.mentor
                        await session.commit()

        referer = request.headers.get("Referer")
        if referer:
            return RedirectResponse(referer)
        else:
            return RedirectResponse(request.url_for("admin:list", identity=self.identity))

    @action(
        name="reject_request",
        label="Reject request",
        confirmation_message="Are you sure you want to reject this request?",
        add_in_detail=True,
        add_in_list=True,
    )
    async def reject_request(self, request: Request):
        pks = request.query_params.get("pks", "").split(",")
        if pks:
            for pk in pks:
                await self.update_model(request, pk, {"status": MentoringRequestStatusEnum.rejected})

        referer = request.headers.get("Referer")
        if referer:
            return RedirectResponse(referer)
        else:
            return RedirectResponse(request.url_for("admin:list", identity=self.identity))

    # Configure form choices for status field
    form_choices = {
        "status": [
            (MentoringRequestStatusEnum.pending.value, "Pending"),
            (MentoringRequestStatusEnum.approved.value, "Approved"),
            (MentoringRequestStatusEnum.rejected.value, "Rejected"),
            (MentoringRequestStatusEnum.withdrawn.value, "Withdrawn"),
        ]
    }
    
    # Configure AJAX references for foreign key fields
    form_ajax_refs = {
        "user": {"fields": ["id", "email", "first_name", "last_name"], "page_size": 20},
    }
    
    # Exclude auto-generated fields from form
    form_excluded_columns = ["uid", "created_at", "updated_on"]
    
    # Configure column formatters
    column_formatters = {
        MentoringRequest.status: format_status,
        "user_name": format_user_name,
        "user_type": format_user_type,
        "description": format_description_preview
    }
    
    async def get_model_objects(self, request):
        """Override to include related objects"""
        return (
            self.session.query(MentoringRequest)
            .options(
                selectinload(MentoringRequest.user)
            )
        )
