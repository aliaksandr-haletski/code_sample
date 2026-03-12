import logging

from server.core.aws.aws_manager import AWSManager

logger = logging.getLogger()
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s: %(levelname)s: %(message)s"
)


class SQSManager(AWSManager):
    async def create_queue(self, queue_name):
        async with await self._get_client("sqs") as client:
            try:
                response = await client.create_queue(QueueName=queue_name)
                logger.info(f"Queue {queue_name} created successfully.")
                return response
            except Exception as e:
                logger.exception(f"Error creating queue {queue_name}: {e}")
                return None

    async def send_message(self, queue_url, message_body):
        async with await self._get_client("sqs") as client:
            try:
                response = await client.send_message(
                    QueueUrl=queue_url, MessageBody=message_body
                )
                logger.info(f"Message sent to queue {queue_url}.")
                return response
            except Exception as e:
                logger.exception(f"Error sending message to queue {queue_url}: {e}")
                return None

    async def receive_messages(self, queue_url, max_messages=1):
        async with await self._get_client("sqs") as client:
            try:
                response = await client.receive_message(
                    QueueUrl=queue_url, MaxNumberOfMessages=max_messages
                )
                messages = response.get("Messages", [])
                logger.info(f"Received messages from queue {queue_url}: {messages}")
                return messages
            except Exception as e:
                logger.exception(
                    f"Error receiving messages from queue {queue_url}: {e}"
                )
                return []

    async def delete_message(self, queue_url, receipt_handle):
        async with await self._get_client("sqs") as client:
            try:
                await client.delete_message(
                    QueueUrl=queue_url, ReceiptHandle=receipt_handle
                )
                logger.info(f"Message deleted from queue {queue_url}.")
            except Exception as e:
                logger.exception(f"Error deleting message from queue {queue_url}: {e}")
