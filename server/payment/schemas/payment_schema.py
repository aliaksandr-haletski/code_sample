import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, field_validator, ConfigDict

from server.payment.enums.payment_enums import PaymentMethodEnum
from server.payment.schemas.return_schema import ReturnSchema
from server.payment.schemas.validators import (
    convert_price_input,
    convert_price_input_allow_zero,
    convert_price_output,
)


class CreatePaymentSchema(BaseModel):
    user_id: int
    payment_method: PaymentMethodEnum
    amount: int
    stripe_amount: int = 0
    vat_amount: int = 0
    tip: int = 0
    failed: bool = False
    payment_intent_id: Optional[str]


class GetPaymentSchema(BaseModel):
    id: int
    user_id: Optional[int]
    amount: Decimal
    payment_method: PaymentMethodEnum
    stripe_amount: int
    vat_amount: int
    tip: int
    failed: bool

    @field_validator("amount", "tip", "vat_amount", "stripe_amount", mode="before")
    def normalize_amount(cls, amount):
        return convert_price_output(amount)

    model_config = ConfigDict(from_attributes=True)


class UpdatePaymentSchema(CreatePaymentSchema):
    """Update payment schema"""


class PaymentBookingSchema(BaseModel):
    id: int
    amount: Decimal
    payment_method: PaymentMethodEnum
    tip: Decimal
    failed: bool
    returns: List[ReturnSchema]
    created_at: datetime.datetime

    @field_validator("amount", "tip", mode="before")
    def normalize_price(cls, amount):
        return convert_price_output(amount)

    model_config = ConfigDict(from_attributes=True)


class PaymentUpdaterSchema(BaseModel):
    total_amount_paid: Decimal
    refund_sum: Decimal
    payments: List[PaymentBookingSchema]

    @field_validator("total_amount_paid", "refund_sum", mode="before")
    def normalize_price(cls, amount):
        return convert_price_output(amount)

    model_config = ConfigDict(from_attributes=True)


class CreatePaymentByCard(BaseModel):
    amount: int
    tip_amount: int = 0
    stripe_card_id: str

    @field_validator("tip_amount", mode="before")
    def normalize_tip(cls, amount):
        return convert_price_input_allow_zero(amount)

    @field_validator("amount", mode="before")
    def normalize_price(cls, amount):
        return convert_price_input(amount)


class CancelPaymentIntentSchema(BaseModel):
    stripe_payment_intent_id: str
