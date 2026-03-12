import asyncio
import functools
from concurrent.futures import ThreadPoolExecutor
from typing import List, Optional

import stripe
from sqlalchemy.ext.asyncio import AsyncSession

from server.config import StripeSettings
from server.payment.decorators.stripe_decorator import (
    duplicate_card_handler,
    stripe_request_handler,
)
from server.payment.schemas.card_schema import StripeCardSchema
from server.payment.schemas.customer_schema import StripeApiCustomer
from server.payment.schemas.payment_intent_schema import (
    StripePaymentIntentCancelSchema,
    StripePaymentIntentSchema,
    StripePaymentIntentWithMetadataSchema,
)
from server.payment.schemas.payment_method import StripePaymentMethod
from server.payment.schemas.stripe_refund_schema import RefundSchema
from server.payment.schemas.stripe_token_schema import TokenSchema
from server.user.models.user import User


class StripeApi:
    stripe = stripe
    stripe.api_key = StripeSettings().STRIPE_PRIVATE_KEY


class StripeCustomerApi(StripeApi):
    @staticmethod
    async def create_stripe_account(
        user: User, session: AsyncSession, commit: bool = True
    ):
        """Create stripe account"""
        stripe_account = StripeCustomerApi().create(
            email=user.email,
            phone=user.phone,
            full_name=user.full_name,
            user_id=user.id,
        )
        user.stripe_id = stripe_account.id
        if commit:
            await session.commit()
        return stripe_account

    @stripe_request_handler
    def get_by_id(self, customer_id: str) -> Optional[StripeApiCustomer]:
        """ """
        response = self.stripe.Customer.retrieve(customer_id)
        customer = StripeApiCustomer(**response)
        return customer

    @stripe_request_handler
    def get_by_email(
        self, email: str, stripe_connected_account_id: str = None
    ) -> Optional[StripeApiCustomer]:
        """ """
        result = self.stripe.Customer.list(
            email=email, stripe_account=stripe_connected_account_id
        )
        if result["data"]:
            customer = StripeApiCustomer(**result["data"][0])
            return customer
        return None

    @stripe_request_handler
    def get_by_jollo_user_id(self, user_id: int, connected_account_id: str):
        result = self.stripe.Customer.search(
            query=f"metadata['jollo_user_id']:'{user_id}'",
            stripe_account=connected_account_id,
        )
        if result["data"]:
            return StripeApiCustomer(**result["data"][0])
        return

    @stripe_request_handler
    def create(
        self, email: str, phone: str, full_name: str, user_id: int
    ) -> StripeApiCustomer:
        """ """
        response = self.stripe.Customer.create(
            id=user_id,
            email=email,
            name=full_name,
            phone=phone,
        )
        customer = StripeApiCustomer(**response)
        return customer

    @stripe_request_handler
    def delete(self, customer_id: str) -> bool:
        """ """
        response = self.stripe.Customer.delete(customer_id)
        return response["deleted"]

    @stripe_request_handler
    def get_payment_methods(
        self, customer_id: str, stripe_connected_account_id: str = None
    ) -> List[StripePaymentMethod]:
        """ """
        result = self.stripe.PaymentMethod.list(
            customer=customer_id, stripe_account=stripe_connected_account_id
        )
        return [StripePaymentMethod(**method_dict) for method_dict in result["data"]]

    @stripe_request_handler
    def copy_card_from_platform_customer_to_connected_account_customer(
        self,
        platform_account_customer_id: str,
        connected_account_customer_id: str,
        platform_account_payment_method_id: str,
        connected_account_id: str,
    ):
        payment_method = StripePaymentMethod(
            **stripe.PaymentMethod.create(
                customer=platform_account_customer_id,
                stripe_account=connected_account_id,
                payment_method=platform_account_payment_method_id,
            )
        )
        response = self.stripe.PaymentMethod.attach(
            payment_method.id,
            customer=connected_account_customer_id,
            stripe_account=connected_account_id,
        )
        return StripePaymentMethod(**response)

    @stripe_request_handler
    def get_or_create_customer_for_connected_account(
        self,
        user_id: int,
        connected_account_id: str,
        email: str,
        phone: str,
        full_name: str,
        platform_customer_id: str,
    ) -> StripeApiCustomer:
        """
        Search or Add customer to connected account
        @param customer_token: token from StripeTokenService().create(customer_id="xxx", connected_account_id="xxx")
        @param connected_account_id: id of connected account in the stripe
        """
        customer = self.get_by_jollo_user_id(
            user_id=user_id, connected_account_id=connected_account_id
        )
        if customer:
            return customer
        return self.clone_customer_to_connected_account(
            user_id=user_id,
            connected_account_id=connected_account_id,
            email=email,
            phone=phone,
            full_name=full_name,
            platform_customer_id=platform_customer_id,
        )

    @stripe_request_handler
    def clone_customer_to_connected_account(
        self,
        user_id: int,
        platform_customer_id: str,
        connected_account_id: str,
        email: str,
        phone: str,
        full_name: str,
    ):
        token = StripeTokenService().create(
            customer_id=platform_customer_id, connected_account_id=connected_account_id
        )
        response = self.stripe.Customer.create(
            source=token.id,
            stripe_account=connected_account_id,
            email=email,
            name=full_name,
            phone=phone,
            metadata={
                "jollo_user_id": user_id,
            },
        )
        return StripeApiCustomer(**response)


class StripeCardService(StripeApi):
    obj = "card"

    @stripe_request_handler
    @duplicate_card_handler
    def create(self, source_token: str, stripe_customer_id: str) -> StripeCardSchema:
        response = self.stripe.Customer.create_source(
            stripe_customer_id, source=source_token
        )
        return StripeCardSchema(**response)

    @stripe_request_handler
    def delete(self, card_id: str, stripe_customer_id: str) -> bool:
        response = self.stripe.Customer.delete_source(stripe_customer_id, card_id)
        return response["deleted"]

    @stripe_request_handler
    def get_by_id(self, card_id, stripe_customer_id) -> StripeCardSchema:
        response = self.stripe.Customer.retrieve_source(stripe_customer_id, card_id)
        card = StripeCardSchema(**response)
        return card

    @stripe_request_handler
    def list(
        self, stripe_customer_id: str = None, limit: int = 100
    ) -> List[StripeCardSchema]:
        response = self.stripe.Customer.list_sources(
            stripe_customer_id, object=self.obj, limit=limit
        )
        return sorted(
            [StripeCardSchema(**data) for data in response["data"]],
            key=lambda card: card.id,
            reverse=True,
        )


class StripePaymentIntentService(StripeApi):
    currency = "gbp"

    @stripe_request_handler
    def create_payment_intent(
        self,
        amount: int,
        user: User,
        stripe_connected_account_customer_id: str,
        stripe_account_id: str,
        stripe_card_id: str,
        tip_amount: int = 0,
    ) -> StripePaymentIntentSchema:
        response = self.stripe.PaymentIntent.create(
            amount=amount,
            currency=self.currency,
            payment_method_types=["card"],
            customer=stripe_connected_account_customer_id,
            payment_method=stripe_card_id,
            confirm=True,
            stripe_account=stripe_account_id,
            receipt_email=user.email,
            metadata={
                "user_id": user.id,
                "tip_amount": tip_amount,
            },
        )
        payment_intent = StripePaymentIntentSchema(**response)
        return payment_intent

    @stripe_request_handler
    def retrieve_payment_intent(
        self, payment_intent_id: str, stripe_connected_account_id: str
    ) -> StripePaymentIntentWithMetadataSchema:
        response = self.stripe.PaymentIntent.retrieve(
            id=payment_intent_id,
            expand=["charges.data.balance_transaction"],
            stripe_account=stripe_connected_account_id,
        )
        payment_intent = StripePaymentIntentWithMetadataSchema(**response)
        return payment_intent

    @stripe_request_handler
    def cancel_payment_intent(
        self, payment_intent_id: str, connected_account_id: str = None
    ) -> StripePaymentIntentCancelSchema:
        response = self.stripe.PaymentIntent.cancel(
            payment_intent_id, stripe_account=connected_account_id
        )
        payment_intent = StripePaymentIntentCancelSchema(**response)
        return payment_intent


class StripeRefundService(StripeApi):
    @stripe_request_handler
    def create(
        self, payment_intent_id: str, amount: int, connected_account_id: str = None
    ) -> RefundSchema:
        """
        Create refund for payment. Refund is Return model in the database
        :param payment_intent_id: id of payment intent in the stripe.
        Payment model stores it in the payment_intent_id field.
        :param amount: amount for refund in penny
        """
        response = self.stripe.Refund.create(
            payment_intent=payment_intent_id,
            amount=amount,
            stripe_account=connected_account_id,
        )
        return RefundSchema(**response)


class StripeTokenService(StripeApi):
    @stripe_request_handler
    def create(self, customer_id, connected_account_id: str):
        token = self.stripe.Token.create(
            customer=customer_id, stripe_account=connected_account_id
        )
        return TokenSchema(**token)


class AsyncStripeCreatePaymentIntent(StripeApi):
    """
    Async wrapper for CreatePaymentIntent
    """

    EXECUTOR = ThreadPoolExecutor(max_workers=5)

    async def get_card_by_id(self, *args, **kwargs):
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            self.EXECUTOR,
            functools.partial(StripeCardService().get_by_id, *args, **kwargs),
        )

    async def get_or_create_customer_for_connected_account(self, *args, **kwargs):
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            self.EXECUTOR,
            functools.partial(
                StripeCustomerApi().get_or_create_customer_for_connected_account,
                *args,
                **kwargs,
            ),
        )

    async def get_payment_methods(self, *args, **kwargs):
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            self.EXECUTOR,
            functools.partial(StripeCustomerApi().get_payment_methods, *args, **kwargs),
        )

    async def create_payment_intent(self, *args, **kwargs):
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            self.EXECUTOR,
            functools.partial(
                StripePaymentIntentService().create_payment_intent, *args, **kwargs
            ),
        )

    async def copy_card_from_platform_customer_to_connected_customer(
        self, *args, **kwargs
    ):
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            self.EXECUTOR,
            functools.partial(
                StripeCustomerApi().copy_card_from_platform_customer_to_connected_account_customer,
                *args,
                **kwargs,
            ),
        )
