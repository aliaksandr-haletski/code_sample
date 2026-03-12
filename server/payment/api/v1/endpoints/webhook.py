from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from server.core.postgres.setup_db import get_session
from server.payment.schemas.stripe_webhook_schema import StripeWebhookSuccessSchema
from server.payment.services.stripe_webhook_service import StripeWebhookService

router = APIRouter()


@router.post("/", response_model=StripeWebhookSuccessSchema)
async def webhook(request: Request, session: AsyncSession = Depends(get_session)):
    return await StripeWebhookService(request=request).handle_webhook(session=session)
