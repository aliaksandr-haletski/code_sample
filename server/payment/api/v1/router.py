from fastapi import APIRouter

from server.payment.api.v1.endpoints.card import router as card_router
from server.payment.api.v1.endpoints.payment import router as payment_router
from server.payment.api.v1.endpoints.webhook import router as webhook_router

router_v1 = APIRouter(prefix="/v1")

router_v1.include_router(webhook_router, prefix="/webhook", tags=["Webhook"])
router_v1.include_router(card_router, prefix="/card", tags=["Card"])
router_v1.include_router(payment_router, prefix="/payment", tags=["Payment"])
