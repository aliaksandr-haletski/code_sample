from pydantic import BaseModel

from server.payment.schemas.payment_method import StripePaymentMethodCard


class TokenSchema(BaseModel):
    id: str
    card: StripePaymentMethodCard
