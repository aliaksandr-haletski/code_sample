import logging

import aioboto3

from server.config import Settings, SettingsAWS

logger = logging.getLogger()
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s: %(levelname)s: %(message)s"
)


class AWSManager:
    @staticmethod
    def _get_credentials():
        """
        Get credentials from .env
        """
        settings = SettingsAWS()
        credentials = {
            "aws_access_key_id": settings.AWS_ACCESS_KEY_ID,
            "aws_secret_access_key": settings.AWS_SECRET_ACCESS_KEY,
            "region_name": settings.AWS_REGION_NAME,
        }
        
        # Add localstack endpoint if configured
        if settings.LOCALSTACK_ENDPOINT_URL:
            credentials["endpoint_url"] = settings.LOCALSTACK_ENDPOINT_URL
        
        base_settings = Settings()
        if base_settings.ENVIRONMENT in ["local", "test", "staging"]:
            credentials["verify"] = False
        
        return credentials

    def _get_session(self):
        """
        Get aioboto3 session
        """
        return aioboto3.Session()

    async def _get_client(self, client_name):
        credentials = self._get_credentials()
        session = self._get_session()
        return session.client(service_name=client_name, **credentials)

    async def _get_resource(self, resource_name):
        credentials = self._get_credentials()
        session = self._get_session()
        return session.resource(service_name=resource_name, **credentials)
