from typing import Dict, List, Union

from fastapi import APIRouter, Depends

from server.payment.schemas.card_schema import (
    StripeCardSchema,
    StripeCardSourceTokenSchema,
)
from server.payment.services.stripe_service import StripeCardService
from server.user.models.user import User
from server.user.services.jwt_auth_service import jwt_auth

router = APIRouter()


@router.get("/", response_model=List[StripeCardSchema])
async def card_list(
    limit: int = 10,
    user_permissions: Dict[str, Union[User, int, bool]] = Depends(jwt_auth),
):
    user = user_permissions.get("user")
    return StripeCardService().list(limit=limit, stripe_customer_id=user.stripe_id)


@router.post("/", response_model=StripeCardSchema, status_code=201)
async def card_create(
    data: StripeCardSourceTokenSchema,
    user_permissions: Dict[str, Union[User, int, bool]] = Depends(jwt_auth),
):
    user = user_permissions.get("user")
    return StripeCardService().create(
        source_token=data.source_token, stripe_customer_id=user.stripe_id
    )
