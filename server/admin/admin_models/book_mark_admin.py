from sqladmin import ModelView
from starlette.requests import Request

from server.book.models.book import BookMark


class BookMarkAdmin(ModelView, model=BookMark):
    name = "Book Mark"
    name_plural = "Book Marks"
    icon = "fa-solid fa-bookmark"

    can_create = True
    can_edit = True
    can_delete = True

    column_list = [
        BookMark.id,
        BookMark.user_id,
        BookMark.book_id,
        BookMark.chapter_id,
        BookMark.verse_id,
        BookMark.start,
        BookMark.end,
        BookMark.text,
        BookMark.created_at,
    ]
    column_searchable_list = [
        BookMark.id,
        BookMark.user_id,
        BookMark.book_id,
        BookMark.chapter_id,
        BookMark.verse_id,
        BookMark.text,
    ]
    column_sortable_list = [
        BookMark.id,
        BookMark.user_id,
        BookMark.book_id,
        BookMark.chapter_id,
        BookMark.verse_id,
        BookMark.created_at,
    ]

    def is_visible(self, request: Request) -> bool:
        return True

    def is_accessible(self, request: Request) -> bool:
        return True 