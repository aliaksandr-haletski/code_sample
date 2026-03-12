from fastapi_mail import ConnectionConfig, MessageSchema

from server.core.celery.tasks import send_email_task


class SESEmailAdapter:
    def __init__(self, settings):
        self.config = ConnectionConfig(
            MAIL_USERNAME=settings.MAIL_USERNAME,
            MAIL_PASSWORD=settings.MAIL_PASSWORD,
            MAIL_FROM=settings.MAIL_FROM,
            MAIL_PORT=465,
            MAIL_SERVER="email-smtp.us-east-1.amazonaws.com",
            MAIL_STARTTLS=True,
            MAIL_SSL_TLS=False,
            USE_CREDENTIALS=True,
            VALIDATE_CERTS=True,
        )

    async def send_email(self, message: MessageSchema):
        """
        Send email by triggering a Celery task for each recipient.
        """
        subject = message.subject

        body = message.body if message.body else message.html

        for recipient in message.recipients:
            send_email_task.delay(recipient, subject, body)
