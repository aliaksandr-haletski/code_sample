import secrets
import warnings
from decimal import Decimal
from typing import Any, Dict, Literal, Optional, Union

from pydantic import AnyUrl, HttpUrl, field_validator
from pydantic_settings import BaseSettings


class CustomBaseSettings(BaseSettings):
    model_config = {
        "env_file": ".env",
        "extra": "ignore",
        "case_sensitive": True,
    }


class Settings(CustomBaseSettings):
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = secrets.token_urlsafe(32)
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 8
    DOMAIN: str = "localhost"
    ENVIRONMENT: Literal["local", "test", "staging", "production"] = "local"
    ALLOWED_ORIGINS: str = "*"
    BACKEND_CORS_ORIGINS: Union[list[AnyUrl], str] = []

    PROJECT_NAME: str = "Study Platform"
    PROJECT_DESCRIPTION: str = "API for the Study Platform backend"
    SENTRY_DSN: Optional[HttpUrl] = None
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "myuser"
    POSTGRES_PASSWORD: str = "mypassword"
    POSTGRES_DB: str = "mydatabase"
    # TEST_POSTGRES_SERVER: str = "localhost"
    # TEST_POSTGRES_PORT: int = 5432
    # TEST_POSTGRES_USER: str = "test_myuser"
    # TEST_POSTGRES_PASSWORD: str = "test_mypassword"
    # TEST_POSTGRES_DB: str = "test_mydatabase"

    SMTP_TLS: bool = True
    SMTP_SSL: bool = False
    SMTP_PORT: int = 587
    SMTP_HOST: Optional[str] = None
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    EMAILS_FROM_EMAIL: Optional[str] = None
    EMAILS_FROM_NAME: Optional[str] = None

    EMAIL_RESET_TOKEN_EXPIRE_HOURS: int = 48
    
    # Session timeout settings
    SESSION_TIMEOUT_MINUTES: int = 60  # Default 1 hour timeout for inactive sessions
    BACKGROUND_TASK_CLEANUP_DAYS: int = 30  # Default 30 days for background task cleanup
    
    # Celery settings
    CELERY_BROKER_URL: str = "redis://redis:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://redis:6379/1"
    REDBEAT_REDIS_URL: str = "redis://redis:6379/2"

    EMAIL_TEST_USER: str = "test@example.com"
    FIRST_SUPERUSER: str = "admin@example.com"
    FIRST_SUPERUSER_PASSWORD: str = "changethis"
    USERS_OPEN_REGISTRATION: bool = False
    FE_SUBMIT_OTP_PAGE: str = "http://localhost:8080/email-verification/"
    FE_CHECK_RECOVERY_CODE_PAGE: str = "http://localhost:8080/forgot-password/"
    FE_BASE: str = "http://localhost:8080/"

    OPENAI_API_KEY: str = ""
    
    # S3 Configuration
    S3_BUCKET_NAME: str = "homework-files"
    S3_ENDPOINT_URL: Optional[str] = None
    CONTACT_EMAIL: str = "aliaksandr.haletski@innowise.com"
    CONTACT_NAME: str = "Haletski Aliaksandr"

    def _check_default_secret(self, var_name: str, value: Optional[str]) -> None:
        if value == "changethis":
            message = (
                f'The value of {var_name} is "changethis", '
                "for security, please change it, at least for deployments."
            )
            if self.ENVIRONMENT == "local":
                warnings.warn(message, stacklevel=1)
            else:
                raise ValueError(message)

    def _enforce_non_default_secrets(self) -> None:
        self._check_default_secret("SECRET_KEY", self.SECRET_KEY)
        self._check_default_secret("POSTGRES_PASSWORD", self.POSTGRES_PASSWORD)
        self._check_default_secret(
            "FIRST_SUPERUSER_PASSWORD", self.FIRST_SUPERUSER_PASSWORD
        )

    @property
    def emails_enabled(self) -> bool:
        return bool(self.SMTP_HOST and self.EMAILS_FROM_EMAIL)

    @property
    def DATABASE_URL(self) -> str:
        # if self.ENVIRONMENT == "test":
        #         return f"postgresql+asyncpg://{self.TEST_POSTGRES_USER}:{self.TEST_POSTGRES_PASSWORD}@{self.TEST_POSTGRES_SERVER}:{self.TEST_POSTGRES_PORT}/{self.TEST_POSTGRES_DB}"

        return f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"

    @property
    def server_host(self) -> str:
        if self.ENVIRONMENT == "local" or self.ENVIRONMENT == "test" or self.ENVIRONMENT == "staging":
            return f"http://{self.DOMAIN}"
        return f"https://{self.DOMAIN}"


settings = Settings()


class MongoDBSettings(CustomBaseSettings):
    MONGODB_URI: str = "mongodb://localhost:27017"
    DATABASE_NAME: str = "mydatabase"


class GoogleAuthSettings(CustomBaseSettings):
    GOOGLE_CLIENT_ID: str = "your_google_client_id"
    GOOGLE_CLIENT_SECRET: str = "your_google_client_secret"
    GOOGLE_REDIRECT_URI: str = "http://localhost:8000/auth/google/callback"
    SECRET_KEY: str = secrets.token_urlsafe(32)


class FirebaseSettings(CustomBaseSettings):
    FIREBASE_CREDENTIALS_PATH: str = "/path/to/your/firebase/credentials.json"


class APNSSettings(CustomBaseSettings):
    APNS_KEY_PATH: str = "/path/to/your/apns/key.p8"
    APNS_BUNDLE_ID: str = "com.example.myapp"
    USE_SANDBOX: bool = True


class StripeSettings(CustomBaseSettings):
    STRIPE_PRIVATE_KEY: str = "your_stripe_private_key"
    STRIPE_WEBHOOK_SECRET: str = "your_stripe_webhook_secret"
    STRIPE_ACCOUNT_ID: str = "account id"


class SettingsJWT(CustomBaseSettings):
    JWT_REFRESH_SECRET_KEY: str = "your_jwt_refresh_secret_key"
    JWT_SECRET_KEY: str = "your_jwt_secret_key"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXP: int = 3600
    JWT_REFRESH_EXP: int = 86400

    @field_validator("JWT_ALGORITHM", mode="before")
    def validate_algorithm(cls, value, info):
        available_algorithms = [
            "HS256",
            "HS384",
            "HS512",
            "ES256",
            "ES384",
            "ES512",
            "RS256",
            "RS384",
            "RS512",
            "PS256",
            "PS384",
            "PS512",
            "EdDSA",
            "ES256K",
        ]
        if value in available_algorithms:
            return value
        raise ValueError("Algorithm can not be found.")


class SettingsEmailService(CustomBaseSettings):
    EMAIL_PROVIDER: Literal["google", "sendgrid", "ses"] = "google"
    MAIL_USERNAME: str = "your_email_username"
    MAIL_PASSWORD: str = "your_email_password"
    MAIL_FROM: str = "your_email@example.com"
    MAIL_PORT: int = 587
    EVOLVE_EMAIL_ADDRESS: str = "your_email@example.com"
    MAIL_SERVER: str = "smtp.gmail.com"


class SettingsCommissionService(CustomBaseSettings):
    VAT_PERCENT: Decimal = Decimal("20")
    DEPOSIT_PERCENT: Decimal = Decimal("10")

    @field_validator("VAT_PERCENT")
    def validate_vat(cls, v: Decimal) -> Decimal:
        if Decimal(0) <= v <= Decimal(100):
            return v
        raise ValueError("VAT percent must be between 0 and 100.")

    @field_validator("DEPOSIT_PERCENT")
    def validate_deposit(cls, v: Decimal) -> Decimal:
        if Decimal(0) <= v <= Decimal(100):
            return v
        raise ValueError("Deposit percent must be between 0 and 100.")


class SettingsAWS(CustomBaseSettings):
    AWS_ACCESS_KEY_ID: str = "access_key"
    AWS_SECRET_ACCESS_KEY: str = "secret_key"
    AWS_REGION_NAME: str = "eu-west-1"
    LOCALSTACK_ENDPOINT_URL: Optional[str] = None
