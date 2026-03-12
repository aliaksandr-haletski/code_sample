from fastapi import HTTPException
from firebase_admin import messaging


class FirebaseNotificationService:
    @staticmethod
    def send_push_notification(title: str, message: str, registration_id: str) -> str:
        message = messaging.Message(
            notification=messaging.Notification(
                title=title,
                body=message,
            ),
            token=registration_id,
        )

        try:
            return messaging.send(message)
        except Exception as e:
            raise HTTPException(
                status_code=500, detail=f"Error sending notification: {str(e)}"
            )
