from fastapi import APIRouter

from server.firebase_notification.api.v1.endpoints.firebase_notification import (
    router as firebase_notification_router,
)

router_v1 = APIRouter(prefix="/v1")

router_v1.include_router(firebase_notification_router)
