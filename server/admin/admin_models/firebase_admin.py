from sqladmin import ModelView
from starlette.requests import Request

from server.firebase_notification.models.firebase_notification import (
    PushNotificationFirebaseSQL,
)


class FirebaseAdmin(ModelView, model=PushNotificationFirebaseSQL):
    name = "Firebase Notification"
    name_plural = "Firebase Notifications"

    can_create = True
    can_edit = True
    can_delete = True

    column_list = [
        PushNotificationFirebaseSQL.id,
        PushNotificationFirebaseSQL.title,
        PushNotificationFirebaseSQL.message,
        PushNotificationFirebaseSQL.registration_id,
    ]
    column_searchable_list = [
        PushNotificationFirebaseSQL.id,
        PushNotificationFirebaseSQL.title,
        PushNotificationFirebaseSQL.message,
        PushNotificationFirebaseSQL.registration_id,
    ]

    def is_visible(self, request: Request) -> bool:
        return True

    def is_accessible(self, request: Request) -> bool:
        return True
