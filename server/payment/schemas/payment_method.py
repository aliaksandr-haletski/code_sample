import datetime

from pydantic import BaseModel


class StripePaymentMethodCard(BaseModel):
    exp_month: int
    exp_year: int
    last4: str
    fingerprint: str


class StripePaymentMethod(BaseModel):
    id: str
    customer: str = None
    type: str
    created: datetime.datetime
    card: StripePaymentMethodCard = None
