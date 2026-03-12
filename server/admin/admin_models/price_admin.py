from sqladmin import ModelView
from starlette.requests import Request

from server.payment.models.payment import Price


class PriceAdmin(ModelView, model=Price):
    name = "Price"
    name_plural = "Prices"

    can_create = True
    can_edit = True
    can_delete = True

    column_list = [
        Price.id,
        Price.price,
        Price.date,
    ]
    column_searchable_list = [
        Price.id,
        Price.price,
        Price.date,
    ]

    def is_visible(self, request: Request) -> bool:
        return True

    def is_accessible(self, request: Request) -> bool:
        return True
