from fastapi import APIRouter

from server.apns_notification.api.v1.endpoints.apns_notification import (
    router as apns_notification_router,
)

router_v1 = APIRouter(prefix="/v1")

router_v1.include_router(apns_notification_router)
