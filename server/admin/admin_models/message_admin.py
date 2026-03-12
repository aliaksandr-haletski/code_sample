from sqladmin import ModelView
from starlette.requests import Request

from server.book.models.book import Message


class MessageAdmin(ModelView, model=Message):
    name = "Message"
    name_plural = "Messages"
    icon = "fa-solid fa-comment"

    can_create = True
    can_edit = True
    can_delete = True

    column_list = [
        Message.id,
        Message.content,
        "question",
        "from_user",
        "to_user",
        Message.is_read,
        Message.created_at,
    ]
    column_details_list = [
        Message.id,
        Message.content,
        "question",
        "from_user",
        "to_user",
        Message.is_read,
        Message.created_at,
        Message.updated_on,
    ]
    column_searchable_list = [
        Message.id,
        Message.content,
        Message.is_read,
        Message.created_at,
    ]
    column_filters = [
        # No filters for now - simple string filters cause errors
    ]
    column_sortable_list = [
        Message.id,
        Message.is_read,
        Message.created_at,
    ]



    def is_visible(self, request: Request) -> bool:
        return True

    def is_accessible(self, request: Request) -> bool:
        return True

    form_ajax_refs = {
        "question": {"fields": ["id", "title"], "page_size": 20},
        "from_user": {"fields": ["id", "email", "first_name", "last_name"], "page_size": 20},
        "to_user": {"fields": ["id", "email", "first_name", "last_name"], "page_size": 20},
    } 