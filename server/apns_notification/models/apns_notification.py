from sqlalchemy import Column, Integer, String

from server.core.postgres.models.base_model import BaseModel


class PushNotificationAPNSSQL(BaseModel):
    __tablename__ = "push_notifications_apns"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    message = Column(String, nullable=False)
    device_token = Column(String, unique=True, nullable=False)
