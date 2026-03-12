from decimal import Decimal, InvalidOperation
from typing import Optional


def convert_price_input_with_format_validation(price):
    try:
        value = Decimal(str(price)) * Decimal(100)
    except (InvalidOperation, TypeError):
        raise ValueError("Incorrect money format presented.")

    if not value % 1 == 0:
        raise ValueError("There can't more than two decimal places.")
    return int(value)


def convert_price_input(price):
    value = convert_price_input_with_format_validation(price)
    if value <= 0:
        raise ValueError("There can be only positive.")
    return int(value)


def convert_price_input_allow_zero(price):
    value = convert_price_input_with_format_validation(price)
    if value < 0:
        raise ValueError("There can not be negative.")
    return int(value)


def convert_price_output(price: int):
    return Decimal(price) / Decimal(100)


def convert_price_output_or_none(price: Optional[int]):
    if price is not None:
        return Decimal(price) / Decimal(100)
