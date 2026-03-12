# Pydantic models that correspond to SQLAlchemy models
from pydantic import BaseModel, ConfigDict


class PushNotificationAPNS(BaseModel):
    title: str
    message: str
    device_token: str

    model_config = ConfigDict(from_attributes=True)
