from sqladmin import ModelView
from starlette.requests import Request

from server.payment.models.payment import Return


class ReturnAdmin(ModelView, model=Return):
    name = "Return"
    name_plural = "Returns"

    can_create = True
    can_edit = True
    can_delete = True

    column_list = [
        Return.id,
        Return.amount,
        Return.payment_id,
        Return.stripe_refund_id,
    ]
    column_searchable_list = [
        Return.id,
        Return.amount,
        Return.payment_id,
        Return.stripe_refund_id,
    ]

    def is_visible(self, request: Request) -> bool:
        return True

    def is_accessible(self, request: Request) -> bool:
        return True
