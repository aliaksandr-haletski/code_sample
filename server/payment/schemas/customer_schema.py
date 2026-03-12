import datetime
from typing import Union

from pydantic import BaseModel, field_validator


class StripeApiCustomer(BaseModel):
    id: str
    email: str
    name: str = None
    phone: str = None
    created: Union[int, datetime.datetime]

    @field_validator("created")
    def created_to_dt(cls, value: int):
        return datetime.datetime.fromtimestamp(value)
