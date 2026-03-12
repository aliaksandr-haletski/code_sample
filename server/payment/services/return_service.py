from typing import Union

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from server.config import StripeSettings
from server.payment.crud.payment import PaymentCRUD
from server.payment.crud.returns import ReturnCRUD
from server.payment.enums.payment_enums import PaymentMethodEnum
from server.payment.models.payment import Payment
from server.payment.schemas.return_schema import (
    CreateReturnSchema,
    CreateReturnWithStripIdSchema,
)
from server.payment.schemas.stripe_refund_schema import RefundSchema
from server.payment.services.stripe_service import StripeRefundService


class ReturnService:
    @staticmethod
    async def _check_other_refunds_for_payment(payment: Payment, session: AsyncSession):
        """Payment can have only one refund"""
        returns = await ReturnCRUD.get_all_by_filter(
            session=session, filters={"payment_id": payment.id}
        )
        if returns:
            raise HTTPException(status_code=400, detail="Payment already has refund")

    @staticmethod
    def _check_amount_refund(payment: Payment, return_data: CreateReturnSchema):
        """We can have only one return for payment"""
        if payment.amount < return_data.amount:
            raise HTTPException(
                status_code=400, detail="Amount for return more than amount of payment"
            )

    async def _validate_refund_input_data(
        self, payment: Payment, return_data: CreateReturnSchema, session: AsyncSession
    ) -> Union[bool, HTTPException]:
        await self._check_other_refunds_for_payment(payment=payment, session=session)
        self._check_amount_refund(payment=payment, return_data=return_data)
        return True

    async def _validate(
        self,
        session: AsyncSession,
        payment: Payment,
        return_data: CreateReturnSchema,
    ) -> Union[bool, HTTPException]:
        await self._validate_refund_input_data(
            payment=payment, return_data=return_data, session=session
        )
        return True

    @staticmethod
    def _create_stripe_refund(
        payment: Payment, return_data: CreateReturnSchema
    ) -> Union[None, RefundSchema]:
        if payment.payment_method == PaymentMethodEnum.card:
            refund = StripeRefundService().create(
                payment_intent_id=payment.payment_intent_id,
                amount=return_data.amount,
                connected_account_id=StripeSettings().STRIPE_ACCOUNT_ID,
            )
            return refund

    async def _create_return_in_db(
        self,
        payment: Payment,
        return_data: CreateReturnSchema,
        session: AsyncSession,
    ):
        stripe_refund = self._create_stripe_refund(payment, return_data)
        return await ReturnCRUD.create(
            input_data=CreateReturnWithStripIdSchema(
                **return_data.model_dump(),
                stripe_refund_id=getattr(stripe_refund, "id", None)
            ),
            session=session,
        )

    async def create_refund(
        self,
        session: AsyncSession,
        return_data: CreateReturnSchema,
    ):
        """Check full admin permissions and make refund"""
        payment = await PaymentCRUD.get_by_id(
            pk=return_data.payment_id, session=session
        )

        await self._validate(
            session=session,
            return_data=return_data,
            payment=payment,
        )
        return await self._create_return_in_db(
            payment=payment, return_data=return_data, session=session
        )
