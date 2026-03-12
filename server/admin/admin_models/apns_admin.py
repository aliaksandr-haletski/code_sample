from sqladmin import ModelView
from starlette.requests import Request

from server.apns_notification.models.apns_notification import (
    PushNotificationAPNSSQL,
)


class APNSAdmin(ModelView, model=PushNotificationAPNSSQL):
    name = "APNS Notification"
    name_plural = "APNS Notifications"

    can_create = True
    can_edit = True
    can_delete = True

    column_list = [
        PushNotificationAPNSSQL.id,
        PushNotificationAPNSSQL.title,
        PushNotificationAPNSSQL.message,
        PushNotificationAPNSSQL.device_token,
    ]
    column_searchable_list = [
        PushNotificationAPNSSQL.id,
        PushNotificationAPNSSQL.title,
        PushNotificationAPNSSQL.message,
        PushNotificationAPNSSQL.device_token,
    ]

    def is_visible(self, request: Request) -> bool:
        return True

    def is_accessible(self, request: Request) -> bool:
        return True
