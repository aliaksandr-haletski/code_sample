from server.core.enums.base_enum import BaseEnum


class TokenEnum(str, BaseEnum):
    apns_token = "apns_notification_token"
    firebase_token = "firebase_notification_token"
