from sqladmin import ModelView, action
from sqladmin.filters import BooleanFilter, StaticValuesFilter
from starlette.responses import RedirectResponse
from starlette.requests import Request

from server.user.models.user import User


class UserAdmin(ModelView, model=User):
    name = "User"
    name_plural = "Users"
    icon = "fa-solid fa-users"

    can_create = True
    can_edit = True
    can_delete = True

    column_list = [
        User.id,
        User.email,
        User.phone,
        User.active,
        User.is_open_to_mentorship,
        User.is_open_to_be_mentor,
        User.is_email_verified,
        "show_mentor_request_message",
        User.first_name,
        User.last_name,
        User.type_,
        User.otp_code,
        User.otp_code_created,
        User.recovery_code,
        User.recovery_code_created,
        User.change_data_opt_code,
        User.change_data_opt_code_created,
    ]
    column_details_list = [
        User.id,
        User.email,
        User.phone,
        User.active,
        User.is_open_to_mentorship,
        User.is_open_to_be_mentor,
        User.is_email_verified,
        "show_mentor_request_message",
        User.first_name,
        User.last_name,
        User.type_,
        User.otp_code,
        User.otp_code_created,
        User.recovery_code,
        User.recovery_code_created,
        User.change_data_opt_code,
        User.change_data_opt_code_created,
        User.created_at,
        User.updated_on,
    ]
    column_searchable_list = [
        User.id,
        User.email,
        User.phone,
        User.active,
        User.is_open_to_mentorship,
        User.is_open_to_be_mentor,
        User.type_,
    ]

    column_filters = [
        # Boolean filters for active and is_email_verified
        BooleanFilter(User.active, title="Active Status"),
        BooleanFilter(User.is_email_verified, title="Email Verified"),
        BooleanFilter(User.is_open_to_mentorship, title="Open to Mentorship"),
        BooleanFilter(User.is_open_to_be_mentor, title="Open to be Mentor"),
        
        # String filter for type_ enum
        StaticValuesFilter(User.type_, title="User Type", values=[
            ("user", "User"),
            ("admin", "Admin"), 
            ("mentor", "Mentor"),
            ("student", "Student"),
            ("manager", "Manager")
        ]),
    ]
    
    column_sortable_list = [
        User.id,
        User.email,
        User.phone,
        User.active,
        User.is_open_to_mentorship,
        User.is_open_to_be_mentor,
        User.type_,
        User.is_email_verified,
    ]

    # Enable filters in the UI
    can_view_details = True
    can_export = True
    
    # Explicitly enable filters
    can_filter = True



    def is_student(self, obj):
        """Safely check if user is a student"""
        try:
            # Avoid SQL queries during serialization
            if not hasattr(obj, '_mentor_relationships_loaded'):
                return "Unknown"
            return "Yes" if any(rel.is_active for rel in obj.mentor_relationships) else "No"
        except:
            return "Error"

    def show_mentor_request_message(self, obj):
        """Format show_mentor_request_message field with emoji indicators"""
        try:
            # Get the computed property value
            show_message = obj.show_mentor_request_message
            if show_message:
                return "Yes (Shows message)"
            else:
                return "No (Hidden)"
        except Exception:
            return "Error"

    def is_visible(self, request: Request) -> bool:
        return True

    def is_accessible(self, request: Request) -> bool:
        return True

    @action(
        name="set_email_verified",
        label="Set email as verified",
        confirmation_message="Are you sure you want to set email as verified?",
        add_in_detail=True,
        add_in_list=True,
    )
    async def set_email_verified(self, request: Request):
        pks = request.query_params.get("pks", "").split(",")
        if pks:
            for pk in pks:
                await self.update_model(request, pk, {"is_email_verified": True})

        referer = request.headers.get("Referer")
        if referer:
            return RedirectResponse(referer)
        else:
            return RedirectResponse(request.url_for("admin:list", identity=self.identity))

    @action(
        name="set_email_unverified",
        label="Set email as unverified",
        confirmation_message="Are you sure you want to set email as unverified?",
        add_in_detail=True,
        add_in_list=True,
    )
    async def set_email_unverified(self, request: Request):
        pks = request.query_params.get("pks", "").split(",")
        if pks:
            for pk in pks:
                await self.update_model(request, pk, {"is_email_verified": False})

        referer = request.headers.get("Referer")
        if referer:
            return RedirectResponse(referer)
        else:
            return RedirectResponse(request.url_for("admin:list", identity=self.identity))

    @action(
        name="set_open_to_mentorship",
        label="Set as student",
        confirmation_message="Are you sure you want to set user as open to mentorship?",
        add_in_detail=True,
        add_in_list=True,
    )
    async def set_open_to_mentorship(self, request: Request):
        pks = request.query_params.get("pks", "").split(",")
        if pks:
            for pk in pks:
                await self.update_model(request, pk, {"is_open_to_mentorship": True})

        referer = request.headers.get("Referer")
        if referer:
            return RedirectResponse(referer)
        else:
            return RedirectResponse(request.url_for("admin:list", identity=self.identity))

    @action(
        name="set_closed_to_mentorship",
        label="Remove student",
        confirmation_message="Are you sure you want to set user as closed to mentorship?",
        add_in_detail=True,
        add_in_list=True,
    )
    async def set_closed_to_mentorship(self, request: Request):
        pks = request.query_params.get("pks", "").split(",")
        if pks:
            for pk in pks:
                await self.update_model(request, pk, {"is_open_to_mentorship": False})

        referer = request.headers.get("Referer")
        if referer:
            return RedirectResponse(referer)
        else:
            return RedirectResponse(request.url_for("admin:list", identity=self.identity))

    @action(
        name="set_open_to_be_mentor",
        label="Set as mentor",
        confirmation_message="Are you sure you want to set user as open to be mentor?",
        add_in_detail=True,
        add_in_list=True,
    )
    async def set_open_to_be_mentor(self, request: Request):
        pks = request.query_params.get("pks", "").split(",")
        if pks:
            for pk in pks:
                await self.update_model(request, pk, {"is_open_to_be_mentor": True})

        referer = request.headers.get("Referer")
        if referer:
            return RedirectResponse(referer)
        else:
            return RedirectResponse(request.url_for("admin:list", identity=self.identity))

    @action(
        name="set_closed_to_be_mentor",
        label="Remove mentor",
        confirmation_message="Are you sure you want to set user as closed to be mentor?",
        add_in_detail=True,
        add_in_list=True,
    )
    async def set_closed_to_be_mentor(self, request: Request):
        pks = request.query_params.get("pks", "").split(",")
        if pks:
            for pk in pks:
                await self.update_model(request, pk, {"is_open_to_be_mentor": False})

        referer = request.headers.get("Referer")
        if referer:
            return RedirectResponse(referer)
        else:
            return RedirectResponse(request.url_for("admin:list", identity=self.identity))
