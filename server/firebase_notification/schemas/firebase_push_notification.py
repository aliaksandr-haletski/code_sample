from pydantic import BaseModel, ConfigDict


class PushNotificationFirebase(BaseModel):
    title: str
    message: str
    registration_id: str

    model_config = ConfigDict(from_attributes=True)


class PushNotificationFirebaseResponse(BaseModel):
    detail: str
    response: str
