from functools import wraps
from typing import Callable

from fastapi import HTTPException
from stripe import (
    APIConnectionError,
    AuthenticationError,
    CardError,
    InvalidRequestError,
    RateLimitError,
    StripeError,
)


def return_stripe_exception(detail):
    raise HTTPException(status_code=400, detail=detail)


def stripe_request_handler(func: Callable):
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            res = func(*args, **kwargs)
            return res
        except CardError as e:
            return_stripe_exception(detail=e.user_message)
        except RateLimitError:
            return_stripe_exception(detail="Rate limit exceeded.")
        except InvalidRequestError:
            return_stripe_exception(detail="Invalid request.")
        except AuthenticationError:
            return_stripe_exception(detail="Authentication failed.")
        except APIConnectionError:
            return_stripe_exception(detail="Can't connect to external stripe API.")
        except StripeError:
            return_stripe_exception(detail="Generic error.")

    return wrapper


def duplicate_card_handler(func: Callable):
    @wraps(func)
    def wrapper(self, *args, **kwargs):
        existing_card_list = self.list(
            stripe_customer_id=kwargs.get("stripe_customer_id")
        )
        card = func(self, *args, **kwargs)
        if any(
            (
                existing_card.fingerprint == card.fingerprint
                for existing_card in existing_card_list
            )
        ):
            self.delete(card.id)
            raise HTTPException(status_code=400, detail="Card already exists.")
        return card

    return wrapper
