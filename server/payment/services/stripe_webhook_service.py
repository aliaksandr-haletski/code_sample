import stripe
from fastapi import HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from server.config import StripeSettings
from server.payment.services.payment_service import PaymentService
from server.payment.services.stripe_service import StripePaymentIntentService


class StripeWebhookService:
    """
    Service to handle webhook events.
    In case of payment intent:
    - success - a payment model obj must be created (failed=False)
    - fail - the created booking table must be moved to unpaid status with a payment model obj created (failed=True)
    """

    SUCCEEDED_STATUS = "payment_intent.succeeded"
    CANCEL_STATUS = "payment_intent.canceled"
    FAILED_STATUS = "payment_intent.payment_failed"

    def __init__(self, request: Request):
        self.request = request
        self.secret = StripeSettings().STRIPE_WEBHOOK_SECRET

    @staticmethod
    async def _get_stripe_connected_account_id(session: AsyncSession):
        stripe_account_id = StripeSettings().STRIPE_ACCOUNT_ID
        return stripe_account_id

    async def _handle_payment_success(self, event, session):
        payment_intent = StripePaymentIntentService().retrieve_payment_intent(
            payment_intent_id=event["data"]["object"]["id"],
            stripe_connected_account_id=await self._get_stripe_connected_account_id(
                session=session,
            ),
        )
        await PaymentService.create_success_payment_by_payment_intent(
            payment_intent=payment_intent, session=session
        )

    async def _handle_payment_failed(self, event, session):
        payment_intent = StripePaymentIntentService().retrieve_payment_intent(
            payment_intent_id=event["data"]["object"]["id"],
            stripe_connected_account_id=await self._get_stripe_connected_account_id(
                session=session,
            ),
        )
        await PaymentService.create_failed_payment_by_payment_intent(
            payment_intent=payment_intent, session=session
        )

    async def _handle_event(self, event, session):
        if not event:
            return
        if event["type"] == self.SUCCEEDED_STATUS:
            await self._handle_payment_success(event, session)
        elif event["type"] in (self.CANCEL_STATUS, self.FAILED_STATUS):
            await self._handle_payment_failed(event, session)

    async def handle_webhook(self, session: AsyncSession):
        sig_header = self.request.headers.get("stripe-signature")
        payload = await self.request.body()
        try:
            event = stripe.Webhook.construct_event(payload, sig_header, self.secret)
        except ValueError:
            raise HTTPException(detail="Invalid Payload.", status_code=400)
        except stripe.error.SignatureVerificationError:
            raise HTTPException(
                detail="Webhook signature verification failed.", status_code=400
            )
        await self._handle_event(event, session)
        return {"success": True}
