from typing import Dict, Union

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from server.core.postgres.setup_db import get_session
from server.payment.schemas.payment_intent_schema import (
    PaymentByCardWithAccountIdSchema,
    StripePaymentIntentCancelSchema,
)
from server.payment.schemas.payment_schema import (
    CancelPaymentIntentSchema,
    CreatePaymentByCard,
)
from server.payment.schemas.return_schema import CreateReturnSchema, ReturnSchema
from server.payment.services.payment_service import PaymentService
from server.payment.services.return_service import ReturnService
from server.user.models.user import User
from server.user.services.jwt_auth_service import jwt_auth

router = APIRouter()


@router.post(
    "/by-card/", response_model=PaymentByCardWithAccountIdSchema, status_code=201
)
async def pay_by_card(
    data: CreatePaymentByCard,
    session: AsyncSession = Depends(get_session),
    user_permissions: Dict[str, Union[User, int, bool]] = Depends(jwt_auth),
):
    return await PaymentService().create_payment_by_card(
        session=session, user=user_permissions.get("user"), payment_data=data
    )


@router.post("/refund/", status_code=201, response_model=ReturnSchema)
async def create_refund(
    data: CreateReturnSchema,
    session: AsyncSession = Depends(get_session),
    user_permissions: Dict[str, Union[User, int, bool]] = Depends(jwt_auth),
):
    return await ReturnService().create_refund(session=session, return_data=data)


@router.post(
    "/cancel/", status_code=201, response_model=StripePaymentIntentCancelSchema
)
async def cancel_payment(
    data: CancelPaymentIntentSchema,
    user_permissions: Dict[str, Union[User, int, bool]] = Depends(jwt_auth),
    session: AsyncSession = Depends(get_session),
):
    return await PaymentService.cancel_payment(
        stripe_payment_intent_id=data.stripe_payment_intent_id,
        session=session,
    )
