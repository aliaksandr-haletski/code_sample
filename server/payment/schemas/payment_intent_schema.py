from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, field_validator

from server.payment.schemas.validators import convert_price_output


class BalanceTransaction(BaseModel):
    fee: int


class ChargeItem(BaseModel):
    balance_transaction: Optional[BalanceTransaction]


class Charges(BaseModel):
    data: List[ChargeItem]


class StripePaymentIntentMetadataSchema(BaseModel):
    user_id: int
    tip_amount: int = 0


class StripePaymentIntentSchema(BaseModel):
    id: str
    amount: int
    status: str
    metadata: dict
    client_secret: str


class StripePaymentIntentCancelSchema(BaseModel):
    id: str
    amount: int
    status: str
    client_secret: str


class PaymentByCardSchema(BaseModel):
    id: str
    amount: Decimal
    status: str
    client_secret: str
    is_host: bool

    @field_validator("amount", mode="before")
    def normalize_amount(cls, amount):
        return convert_price_output(amount)


class PaymentByCardWithAccountIdSchema(PaymentByCardSchema):
    stripe_account_id: Optional[str]


class StripePaymentIntentWithMetadataSchema(StripePaymentIntentSchema):
    metadata: StripePaymentIntentMetadataSchema
    charges: Optional[Charges]
