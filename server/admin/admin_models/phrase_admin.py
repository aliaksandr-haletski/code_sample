from sqladmin import ModelView
from starlette.requests import Request

from server.book.models.book import Phrase


class PhraseAdmin(ModelView, model=Phrase):
    name = "Phrase"
    name_plural = "Phrases"
    icon = "fa-solid fa-quote-right"

    can_create = True
    can_edit = True
    can_delete = True

    column_list = [
        "id",
        "order",
        "book",
        "chapter",
        "verse",
        "text",
        "text_short",
        "created_at",
    ]
    column_searchable_list = [
        "id",
        "created_at",
    ]

    def is_visible(self, request: Request) -> bool:
        return True

    def is_accessible(self, request: Request) -> bool:
        return True

    @staticmethod
    def text_short(obj):
        return obj.text[:50] if bool(obj.text) else ""
