from enum import auto

from server.core.enums.base_enum import BaseEnum


class WeekDaysEnum(BaseEnum):
    Monday = auto()
    Tuesday = auto()
    Wednesday = auto()
    Thursday = auto()
    Friday = auto()
    Saturday = auto()
    Sunday = auto()


class PaymentMethodEnum(BaseEnum):
    card = auto()
    cash = auto()
