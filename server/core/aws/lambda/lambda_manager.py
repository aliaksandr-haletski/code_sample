import logging
import os

from server.config import SettingsAWS
from server.core.aws.aws_manager import AWSManager

logger = logging.getLogger()
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s: %(levelname)s: %(message)s"
)


LAMBDA_ZIP = "lambda/lambda.zip"


class LambdaManager(AWSManager):
    @staticmethod
    def create_lambda_zip():
        """
        Generate ZIP file for lambda function.
        """
        # write down in console: zip -r lambda.zip .

    def create_lambda(self, function_name):
        """
        Creates a Lambda function in LocalStack.
        """
        logger.info("-----CREATE LAMBDA FUNCTION-----")
        try:
            lambda_client = self._get_client("lambda")
            logger.info("-----GET LAMBDA CLIENT-----")
            with open(LAMBDA_ZIP, "rb") as f:
                zipped_code = f.read()
            logger.info("-----TRY TO CREATE FUNCTION-----")
            lambda_client.create_function(
                FunctionName=function_name,
                Runtime="python3.8",
                Role="arn:aws:iam::000000000000:role/lambda-role",
                Handler=function_name + ".handler",
                Code=dict(ZipFile=zipped_code),
                Environment={
                    "Variables": {
                        "LOCALSTACK": "True",
                        "AWS_ACCESS_KEY_ID": SettingsAWS.AWS_ACCESS_KEY_ID,
                        "AWS_SECRET_ACCESS_KEY": SettingsAWS.AWS_SECRET_ACCESS_KEY,
                        "AWS_REGION": SettingsAWS.AWS_REGION_NAME,
                    }
                },
            )
        except Exception as e:
            logger.exception(e)

    def delete_lambda(self, function_name):
        """
        Deletes the specified lambda function.
        """
        try:
            lambda_client = self._get_client("lambda")
            lambda_client.delete_function(FunctionName=function_name)
            # remove the lambda function zip file
            os.remove(LAMBDA_ZIP)
        except Exception as e:
            logger.exception("Error while deleting lambda function")
            raise e

    def invoke_function(self, function_name, payload: bytes):
        """
        Invokes the specified function and returns the result.
        """
        try:
            lambda_client = self._get_client("lambda")
            response = lambda_client.invoke(
                FunctionName=function_name, InvocationType="Event", Payload=payload
            )
            logger.info(response)
        except Exception as e:
            logger.exception("Error while invoking function")
            raise e
