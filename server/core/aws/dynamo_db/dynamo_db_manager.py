import logging

from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from server.config import settings
from server.core.aws.aws_manager import AWSManager

logger = logging.getLogger()
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s: %(levelname)s: %(message)s"
)


class DynamoDBManage(AWSManager):
    def __init__(self):
        self.table = self.get_table()

    def get_table(self):
        resource = self._get_resource("dynamodb")
        client = self._get_client("dynamodb")

        try:
            logger.info("Trying to create table...")
            table = resource.create_table(
                TableName=settings.DYNAMODB_TABLE_NAME,
                KeySchema=[
                    {"AttributeName": "user_id", "KeyType": "HASH"},
                ],
                AttributeDefinitions=[
                    {"AttributeName": "user_id", "AttributeType": "S"},
                    {"AttributeName": "user_uuid", "AttributeType": "S"},
                ],
                GlobalSecondaryIndexes=[
                    {
                        "IndexName": "user_uuid-index",
                        "KeySchema": [
                            {"AttributeName": "user_uuid", "KeyType": "HASH"},
                            {"AttributeName": "user_id", "KeyType": "RANGE"},
                        ],
                        "Projection": {"ProjectionType": "ALL"},
                        "ProvisionedThroughput": {
                            "ReadCapacityUnits": 5,
                            "WriteCapacityUnits": 5,
                        },
                    }
                ],
                ProvisionedThroughput={
                    "ReadCapacityUnits": 10,
                    "WriteCapacityUnits": 10,
                },
            )
            logger.info("Table successfully created.")
        except client.exceptions.ResourceInUseException:
            logger.info("Table has already exists.")
            table = resource.Table(settings.DYNAMODB_TABLE_NAME)
            logger.info("Get table by name.")
        return table

    def query(self, user_uuid):
        table = self.get_table()
        items = table.query(
            IndexName="user_uuid-index",
            KeyConditionExpression=Key("user_uuid").eq(user_uuid),
        )
        return items.get("Items", [])

    def delete_table(self):
        client = self._get_client("dynamodb")
        client.delete_table(TableName=settings.DYNAMODB_TABLE_NAME)

    def put_item(self, user_id: dict):
        response = self.table.put_item(Item=user_id)
        return response

    def get_item(self, user_id: str):
        try:
            response = self.table.get_item(Key={"user_id": user_id})
            return response.get("Item", [])
        except ClientError as e:
            logger.error(e.response["Error"]["Message"])

    def delete_item(self, user_id: str):
        response = self.table.delete_item(Item={"user_id": user_id})
        return response

    def update_item(self, page_id: str):
        response = self.table.update_item(Item={"page_id": page_id})
        return response

    def get_all(self):
        response = self.table.scan()
        return response.get("Items", [])
