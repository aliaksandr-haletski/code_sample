import logging

from server.core.aws.aws_manager import AWSManager

logger = logging.getLogger()
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s: %(levelname)s: %(message)s"
)


class S3Manager(AWSManager):
    async def create_bucket(self, bucket_name):
        # First check if bucket already exists
        if await self.bucket_exists(bucket_name):
            logger.info(f"Bucket {bucket_name} already exists.")
            return None
            
        credentials = self._get_credentials()
        async with await self._get_client("s3") as client:
            try:
                # Check if we're using LocalStack
                is_localstack = credentials.get("endpoint_url") is not None
                
                if is_localstack:
                    # For LocalStack, don't specify LocationConstraint
                    response = await client.create_bucket(Bucket=bucket_name)
                else:
                    # For real AWS, specify LocationConstraint
                    # Special case for us-east-1 (default region)
                    if credentials["region_name"] == "us-east-1":
                        response = await client.create_bucket(Bucket=bucket_name)
                    else:
                        response = await client.create_bucket(
                            Bucket=bucket_name,
                            CreateBucketConfiguration={
                                "LocationConstraint": credentials["region_name"]
                            },
                        )
                
                logger.info(f"Bucket {bucket_name} created successfully.")
                return response
            except (
                client.exceptions.BucketAlreadyExists,
                client.exceptions.BucketAlreadyOwnedByYou,
            ):
                logger.info(f"Bucket {bucket_name} already exists.")
            except Exception as e:
                logger.exception(f"Error creating bucket {bucket_name}: {e}")

    async def upload_file(self, file_name, bucket_name, object_name=None):
        if object_name is None:
            object_name = file_name
        async with await self._get_client("s3") as client:
            try:
                await client.upload_file(file_name, bucket_name, object_name)
                logger.info(
                    f"File {file_name} uploaded to {bucket_name}/{object_name}."
                )
            except Exception as e:
                logger.exception(
                    f"Error uploading file {file_name} to {bucket_name}/{object_name}: {e}"
                )

    async def download_file(self, bucket_name, object_name, file_name):
        async with await self._get_client("s3") as client:
            try:
                await client.download_file(bucket_name, object_name, file_name)
                logger.info(
                    f"File {file_name} downloaded from {bucket_name}/{object_name}."
                )
            except Exception as e:
                logger.exception(
                    f"Error downloading file {file_name} from {bucket_name}/{object_name}: {e}"
                )

    async def list_buckets(self):
        async with await self._get_client("s3") as client:
            try:
                response = await client.list_buckets()
                buckets = [bucket["Name"] for bucket in response["Buckets"]]
                logger.info(f"Buckets: {buckets}")
                return buckets
            except Exception as e:
                logger.exception(f"Error listing buckets: {e}")
                return []

    async def bucket_exists(self, bucket_name):
        """Check if bucket exists"""
        async with await self._get_client("s3") as client:
            try:
                await client.head_bucket(Bucket=bucket_name)
                return True
            except client.exceptions.NoSuchBucket:
                return False
            except Exception as e:
                logger.exception(f"Error checking if bucket {bucket_name} exists: {e}")
                return False

    async def list_objects(self, bucket_name):
        async with await self._get_client("s3") as client:
            try:
                response = await client.list_objects_v2(Bucket=bucket_name)
                objects = [obj["Key"] for obj in response.get("Contents", [])]
                logger.info(f"Objects in {bucket_name}: {objects}")
                return objects
            except Exception as e:
                logger.exception(f"Error listing objects in bucket {bucket_name}: {e}")
                return []

    async def get_object(self, bucket_name, object_name):
        async with await self._get_client("s3") as client:
            try:
                response = await client.get_object(Bucket=bucket_name, Key=object_name)
                body = await response["Body"].read()
                logger.info(f"Object {object_name} in {bucket_name}: {body}")
                return body
            except Exception as e:
                logger.exception(
                    f"Error getting object {object_name} from bucket {bucket_name}: {e}"
                )

    async def put_object(self, bucket_name, key, data):
        """Upload data (dict/str/bytes) to S3 object."""
        import json
        async with await self._get_client("s3") as client:
            try:
                if isinstance(data, dict):
                    body = json.dumps(data)
                else:
                    body = data
                await client.put_object(Bucket=bucket_name, Key=key, Body=body)
                logger.info(f"Object {key} uploaded to {bucket_name}.")
            except Exception as e:
                logger.exception(f"Error putting object {key} to bucket {bucket_name}: {e}")
