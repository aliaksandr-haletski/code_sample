from decimal import Decimal
from typing import Union

from sqlalchemy.ext.asyncio import AsyncSession

from server.config import SettingsCommissionService, StripeSettings
from server.payment.crud.payment import PaymentCRUD
from server.payment.enums.payment_enums import PaymentMethodEnum
from server.payment.schemas.payment_intent_schema import (
    StripePaymentIntentWithMetadataSchema,
)
from server.payment.schemas.payment_method import StripePaymentMethod
from server.payment.schemas.payment_schema import (
    CreatePaymentByCard,
    CreatePaymentSchema,
)
from server.payment.services.stripe_service import AsyncStripeCreatePaymentIntent
from server.user.models.user import User


class PaymentService:
    VAT_PERCENT = SettingsCommissionService().VAT_PERCENT

    @classmethod
    def get_vat(cls, amount: int) -> int:
        return int(amount * cls.VAT_PERCENT / Decimal(100))

    @classmethod
    async def create_success_payment_by_payment_intent(
        cls,
        payment_intent: StripePaymentIntentWithMetadataSchema,
        session: AsyncSession,
    ):
        """
        Function to create a payment if stripe payment intent succeeded.
        Stripe fee can be detected only if the payment succeeded.
        :param payment_intent:
        :param session:
        :return: payment model object
        """
        stripe_fee = payment_intent.charges.data[0].balance_transaction.fee
        vat_amount = cls.get_vat(amount=payment_intent.amount)
        return await PaymentCRUD.create(
            input_data=CreatePaymentSchema(
                user_id=payment_intent.metadata.user_id,
                payment_method=PaymentMethodEnum.card,
                amount=payment_intent.amount,
                stripe_amount=stripe_fee,
                vat_amount=vat_amount,
                tip=payment_intent.metadata.tip_amount,
                payment_intent_id=payment_intent.id,
            ),
            session=session,
        )

    @classmethod
    async def create_failed_payment_by_payment_intent(
        cls,
        payment_intent: StripePaymentIntentWithMetadataSchema,
        session: AsyncSession,
    ):
        """
        Function to create a payment if stripe payment intent failed.
        :param payment_intent:
        :param session:
        :return: payment model object
        """
        return await PaymentCRUD.create(
            input_data=CreatePaymentSchema(
                user_id=payment_intent.metadata.user_id,
                payment_method=PaymentMethodEnum.card,
                amount=payment_intent.amount,
                tip=payment_intent.metadata.tip_amount,
                failed=True,
                payment_intent_id=payment_intent.id,
            ),
            session=session,
        )

    @staticmethod
    async def _find_card_by_fingerprint(
        connected_account_customer_id: str,
        card_fingerprint: str,
        connected_account_id: str,
    ) -> Union[StripePaymentMethod, None]:
        """
        Finds card in the card of customer from connected account. Fingerprint is unique for every card.
        Stripe platform account and stripe connected account have same card with different stripe id, bit this card has
        same fingerprint.
        @param connected_account_customer_id is customer id on the connected account
        @param card_fingerprint is fingerprint of card for payment on the platforma account
        @connected_account_id is id of connected account for search cards
        """
        connected_account_customer_cards = (
            await AsyncStripeCreatePaymentIntent().get_payment_methods(
                customer_id=connected_account_customer_id,
                stripe_connected_account_id=connected_account_id,
            )
        )
        card_for_payment = [
            card
            for card in connected_account_customer_cards
            if getattr(card.card, "fingerprint", None) == card_fingerprint
        ]
        return card_for_payment[0] if card_for_payment else None

    async def _create_stripe_payment_from_existing_card(
        self,
        user: User,
        stripe_card_id: str,
        connected_account_customer_id: str,
        amount: int,
        tip_amount: int,
    ):
        """
        Creates payment intent from customer card on the connected account
        """
        stripe_payment_intent = (
            await AsyncStripeCreatePaymentIntent().create_payment_intent(
                amount=amount + tip_amount,
                user=user,
                stripe_account_id=StripeSettings().STRIPE_ACCOUNT_ID,
                stripe_card_id=stripe_card_id,
                tip_amount=tip_amount,
                stripe_connected_account_customer_id=connected_account_customer_id,
            )
        )
        return {
            **stripe_payment_intent.dict(),
            "user_id": user.id,
            "stripe_account_id": StripeSettings().STRIPE_ACCOUNT_ID,
        }

    async def _add_card_to_connected_account_customer_and_create_payment(
        self,
        user: User,
        connected_account_customer_id: str,
        amount: int,
        tip_amount: int,
        platform_account_customer_card_id: str,
    ):
        """
        Case customer of the connected account doesn't have copy of card from platform account customer.
        Copies card from platform account customer to the connected account customer and creates payments from it.
        """
        copied_card = await AsyncStripeCreatePaymentIntent().copy_card_from_platform_customer_to_connected_customer(
            platform_account_customer_id=user.stripe_id,
            connected_account_customer_id=connected_account_customer_id,
            platform_account_payment_method_id=platform_account_customer_card_id,
            connected_account_id=StripeSettings().STRIPE_ACCOUNT_ID,
        )
        return await self._create_stripe_payment_from_existing_card(
            stripe_card_id=copied_card.id,
            user=user,
            connected_account_customer_id=connected_account_customer_id,
            amount=amount,
            tip_amount=tip_amount,
        )

    async def create_stripe_payment(
        self,
        user: User,
        tip_amount: int,
        amount: int,
        platform_account_customer_card_id: str,
    ):
        """
        Gets customer and card on the platform account.
        Every connected account has copy of customer and customer cards if customer pay for this connected account.
        Customer can have 5 card on the platform account, but pay for connected account from 2 cards.
        Customer on the connected account have 2 cards in this case.
        Creates payment intent from customer card on the connected account
        """
        customer_card_platform_account = (
            await AsyncStripeCreatePaymentIntent().get_card_by_id(
                card_id=platform_account_customer_card_id,
                stripe_customer_id=user.stripe_id,
            )
        )
        connected_account_customer = await AsyncStripeCreatePaymentIntent().get_or_create_customer_for_connected_account(
            user_id=user.id,
            connected_account_id=StripeSettings().STRIPE_ACCOUNT_ID,
            email=user.email,
            phone=user.phone,
            full_name=user.full_name,
            platform_customer_id=user.stripe_id,
        )
        connected_account_customer_card = await self._find_card_by_fingerprint(
            connected_account_customer_id=connected_account_customer.id,
            card_fingerprint=customer_card_platform_account.fingerprint,
            connected_account_id=StripeSettings().STRIPE_ACCOUNT_ID,
        )
        if connected_account_customer_card:
            return await self._create_stripe_payment_from_existing_card(
                stripe_card_id=connected_account_customer_card.id,
                user=user,
                connected_account_customer_id=connected_account_customer.id,
                tip_amount=tip_amount,
                amount=amount,
            )
        return await self._add_card_to_connected_account_customer_and_create_payment(
            user=user,
            connected_account_customer_id=connected_account_customer.id,
            tip_amount=tip_amount,
            amount=amount,
            platform_account_customer_card_id=platform_account_customer_card_id,
        )

    async def create_payment_by_card(
        self, user: User, payment_data: CreatePaymentByCard, session: AsyncSession
    ):
        # Add some logic to connect user and object to pay
        return await self.create_stripe_payment(
            user=user,
            tip_amount=payment_data.tip_amount,
            amount=payment_data.amount,
            platform_account_customer_card_id=payment_data.stripe_card_id,
        )
