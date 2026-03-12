from sqladmin import ModelView
from starlette.requests import Request

from server.payment.models.payment import Payment


class PaymentAdmin(ModelView, model=Payment):
    name = "Payment"
    name_plural = "Payments"

    can_create = True
    can_edit = True
    can_delete = True

    column_list = [
        Payment.id,
        Payment.user_id,
        Payment.amount,
        Payment.payment_method,
        Payment.stripe_amount,
        Payment.vat_amount,
        Payment.tip,
        Payment.failed,
        Payment.payment_intent_id,
        Payment.created_at,
    ]
    column_searchable_list = [
        Payment.id,
        Payment.user_id,
        Payment.payment_method,
        Payment.payment_intent_id,
        Payment.created_at,
    ]

    def is_visible(self, request: Request) -> bool:
        return True

    def is_accessible(self, request: Request) -> bool:
        return True
