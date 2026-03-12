import os

from fastapi import HTTPException
from pushjack import APNSResponse

from server.apns_notification.setup_apns import get_apns_client


class APNSNotificationService:
    @staticmethod
    def send_notification(token: str, alert_message: str):
        apns_client = get_apns_client()

        # Create the payload for the notification
        payload = APNSNotificationService._get_notification_payload(alert_message)

        try:
            # Send the notification
            response = apns_client.send(token, payload)

            return APNSNotificationService._get_response_with_status(response)
        except Exception as e:
            # Handle any exceptions that occur during sending
            raise HTTPException(
                status_code=500, detail=f"Error sending notification: {str(e)}"
            )

    @staticmethod
    def _get_notification_payload(alert_message: str) -> dict:
        return {
            "alert": alert_message,
            "sound": os.getenv("APNS_SOUND"),
            "badge": os.getenv("APNS_BADGE"),
        }

    @staticmethod
    def _get_response_with_status(response: APNSResponse):
        if response.successes:
            return {"status": "success", "message": "Notification sent successfully"}
        else:
            return {
                "status": "failure",
                "message": "Failed to send notification",
                "errors": response.errors,
            }
