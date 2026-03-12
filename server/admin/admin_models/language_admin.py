from sqladmin import ModelView
from starlette.requests import Request

from server.book.models.book import Language


class LanguageAdmin(ModelView, model=Language):
    name = "Language"
    name_plural = "Languages"
    icon = "fa-solid fa-globe"

    can_create = True
    can_edit = True
    can_delete = True

    column_list = [
        Language.id,
        Language.code,
        Language.name,
        Language.name_native,
    ]
    column_searchable_list = [
        Language.id,
        Language.code,
        Language.name,
        Language.name_native,
    ]

    def is_visible(self, request: Request) -> bool:
        return True

    def is_accessible(self, request: Request) -> bool:
        return True
