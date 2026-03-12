from pydantic import BaseModel


class StripeCardSchema(BaseModel):
    id: str
    object: str
    brand: str
    country: str
    exp_month: int
    exp_year: int
    last4: str
    fingerprint: str


class StripeCardSourceTokenSchema(BaseModel):
    source_token: str
