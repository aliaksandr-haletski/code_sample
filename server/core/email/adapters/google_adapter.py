import asyncio
from fastapi_mail import ConnectionConfig, MessageSchema

from server.core.celery.tasks import send_email_task


class GoogleEmailAdapter:
    def __init__(self, settings):
        self.config = ConnectionConfig(
            MAIL_USERNAME=settings.MAIL_USERNAME,
            MAIL_PASSWORD=settings.MAIL_PASSWORD,
            MAIL_FROM=settings.MAIL_FROM,
            MAIL_PORT=settings.MAIL_PORT,
            MAIL_SERVER="smtp.gmail.com",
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
        body_type = message.subtype.value if message.subtype else "plain"

        print(f"GA {message.subtype=}")
        
        # Create tasks for each recipient to avoid greenlet_spawn issues
        tasks = []
        for recipient in message.recipients:
            # Run Celery task in thread pool to avoid async context issues
            task = asyncio.get_event_loop().run_in_executor(
                None, 
                lambda r=recipient, s=subject, b=body, bt=body_type: send_email_task.delay(r, s, b, bt)
            )
            tasks.append(task)
        
        # Wait for all tasks to be queued
        await asyncio.gather(*tasks, return_exceptions=True)

