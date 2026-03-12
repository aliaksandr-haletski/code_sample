import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from server.config import settings

logger = logging.getLogger()
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s: %(levelname)s: %(message)s"
)


def send_email(recipient: str, subject: str, body: str, body_type: str = "plain"):
    """Send email via smtp"""
    try:
        msg = MIMEMultipart()
        msg["From"] = f"{settings.EMAILS_FROM_NAME}"
        msg["To"] = recipient
        msg["Subject"] = subject

        msg.attach(MIMEText(body, body_type, "utf-8"))
        logger.info(f"msg: {msg.as_string()} {body_type=}")

        if settings.SMTP_HOST is None:
            raise ValueError("SMTP_HOST is not set")

        if settings.SMTP_USER is None:
            raise ValueError("SMTP_USER is not set")

        if settings.SMTP_PASSWORD is None:
            raise ValueError("SMTP_PASSWORD is not set")

        server = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT)
        server.starttls()

        server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        server.sendmail(msg["From"], msg["To"], msg.as_string())
        server.quit()

        return f"Successfully sent email to {recipient}"
    except Exception as e:
        return f"Failed to send email: {str(e)}"
