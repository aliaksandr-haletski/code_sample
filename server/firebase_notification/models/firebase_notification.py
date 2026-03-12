from sqlalchemy import Column, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from server.core.postgres.models.base_model import BaseModel


class PushNotificationFirebaseSQL(BaseModel):
    __tablename__ = "push_notifications_firebase"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    message = Column(String, nullable=False)
    registration_id = Column(String, unique=True, nullable=False)
    user_id = Column(ForeignKey("user.id", ondelete="CASCADE"), nullable=False)

    user = relationship("User")
