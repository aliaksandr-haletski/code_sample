import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, field_validator, model_validator, ConfigDict

from server.payment.enums.payment_enums import WeekDaysEnum
from server.payment.schemas.validators import convert_price_input, convert_price_output


class CreatePriceSchema(BaseModel):
    week_day: Optional[WeekDaysEnum]
    date: Optional[datetime.date]
    price: int

    @field_validator("price", mode="before")
    def normalize_price(cls, amount):
        return convert_price_input(amount)

    @model_validator(mode="before")
    def check_fields_len(cls, values):
        if values.get("week_day") and values.get("date"):
            raise ValueError("You must add only date or weekday")
        return values

    model_config = ConfigDict(from_attributes=True)


class UpdatePriceSchema(BaseModel):
    """Update price schema"""

    @field_validator("price", mode="before")
    def normalize_price(cls, amount):
        return convert_price_input(amount)

    id: int
    price: int

    model_config = ConfigDict(from_attributes=True)


class GetPriceSchema(BaseModel):
    id: int
    week_day: Optional[WeekDaysEnum]
    date: Optional[datetime.date]
    price: Decimal

    @field_validator("price", mode="before")
    def normalize_price(cls, amount):
        return convert_price_output(amount)

    model_config = ConfigDict(from_attributes=True)


class BulkEditPriceSchema(BaseModel):
    selection_date: datetime.date
    create: Optional[List[CreatePriceSchema]]
    update: Optional[List[UpdatePriceSchema]]
    delete_ids: Optional[List[int]]

    @model_validator(mode="before")
    def check_fields_len(cls, values):
        if (
            not values.get("create")
            and not values.get("update")
            and not values.get("delete_ids")
        ):
            raise ValueError("Empty json")
        return values

    model_config = ConfigDict(from_attributes=True)
