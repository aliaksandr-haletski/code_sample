from sqladmin import ModelView
from starlette.requests import Request

from server.book.models.book import PhraseMapper


class PhraseMapperAdmin(ModelView, model=PhraseMapper):
    name = "PhraseMapper"
    name_plural = "PhrasesMapper"

    can_create = True
    can_edit = True
    can_delete = True

    column_list = [
        PhraseMapper.id,
        "from_phrase",
        "to_phrase",
        PhraseMapper.created_at,
    ]
    column_searchable_list = [
        PhraseMapper.id,
        PhraseMapper.created_at,
    ]

    def is_visible(self, request: Request) -> bool:
        return True

    def is_accessible(self, request: Request) -> bool:
        return True
