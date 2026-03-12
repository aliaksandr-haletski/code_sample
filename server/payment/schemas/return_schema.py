from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, field_validator, ConfigDict

from server.payment.schemas.validators import convert_price_input, convert_price_output


class CreateReturnSchema(BaseModel):
    """Use for post in API"""

    amount: Decimal
    payment_id: int

    @field_validator("amount", mode="before")
    def normalize_price(cls, amount):
        return convert_price_input(amount)


class CreateReturnWithStripIdSchema(BaseModel):
    """
    CreateReturnSchema + CreateAPIReturnWithStripIdSchema are used together.
    CreateAPIReturnWithStripIdSchema is used for creating record in a db.
    Get data using CreateReturnSchema from API, make refund using stripe API.
    Data are field from CreateReturnSchema + id of refund from strip
    """

    amount: int
    payment_id: int
    stripe_refund_id: Optional[str]


class UpdateReturnSchema(CreateReturnSchema):
    """Update return schema"""


class ReturnSchema(BaseModel):
    id: int
    amount: Decimal
    payment_id: int

    @field_validator("amount", mode="before")
    def normalize_amount(cls, amount):
        return convert_price_output(amount)

    model_config = ConfigDict(from_attributes=True)


class ReturnWithoutConversionToPoundsSchema(BaseModel):
    id: int
    amount: int
    payment_id: int

    model_config = ConfigDict(from_attributes=True)
