from fastapi import APIRouter

from server.firebase_notification.api.v1 import router_v1

router = APIRouter()
router.include_router(router_v1)
