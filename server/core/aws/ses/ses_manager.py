import logging

from server.core.aws.aws_manager import AWSManager

logger = logging.getLogger()
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s: %(levelname)s: %(message)s"
)


class SESManager(AWSManager):
    async def send_email(self, source, to_addresses, subject, body):
        async with await self._get_client("ses") as client:
            try:
                response = await client.send_email(
                    Source=source,
                    Destination={"ToAddresses": to_addresses},
                    Message={
                        "Subject": {"Data": subject},
                        "Body": {"Text": {"Data": body}},
                    },
                )
                logger.info(f"Email sent successfully: {response['MessageId']}")
                return response
            except Exception as e:
                logger.exception(f"Error sending email: {e}")
                return None

    async def verify_email_identity(self, email):
        async with await self._get_client("ses") as client:
            try:
                response = await client.verify_email_identity(EmailAddress=email)
                logger.info(f"Verification email sent to {email}")
                return response
            except Exception as e:
                logger.exception(f"Error verifying email identity: {e}")
                return None

    async def list_verified_email_addresses(self):
        async with await self._get_client("ses") as client:
            try:
                response = await client.list_verified_email_addresses()
                verified_emails = response["VerifiedEmailAddresses"]
                logger.info(f"Verified email addresses: {verified_emails}")
                return verified_emails
            except Exception as e:
                logger.exception(f"Error listing verified email addresses: {e}")
                return []
