from sqladmin import ModelView
from starlette.requests import Request

from server.book.models.book import Translation


class TranslationAdmin(ModelView, model=Translation):
    name = "Translation"
    name_plural = "Translations"
    icon = "fa-solid fa-language"

    can_create = True
    can_edit = True
    can_delete = True

    column_list = [
        Translation.id,
        Translation.code,
        Translation.name,
        "language",
    ]
    column_searchable_list = [
        Translation.id,
        Translation.name,
    ]

    def is_visible(self, request: Request) -> bool:
        return True

    def is_accessible(self, request: Request) -> bool:
        return True
