import sqlalchemy as sa
from datetime import datetime, timezone

from server.core.postgres.models.base_model import BaseTimeStampedUUIDModel


class BackgroundTask(BaseTimeStampedUUIDModel):
    """Model for tracking Celery background tasks"""
    __tablename__ = "background_tasks"

    id = sa.Column(sa.Integer, primary_key=True, index=True)
    task_id = sa.Column(sa.String, unique=True, index=True)  # Celery task UUID
    name = sa.Column(sa.String, nullable=False)  # Task name/function name
    status = sa.Column(sa.String, default="PENDING")  # PENDING, STARTED, SUCCESS, FAILURE
    args = sa.Column(sa.JSON, nullable=True)  # Task arguments
    result = sa.Column(sa.JSON, nullable=True)  # Task result
    error = sa.Column(sa.String, nullable=True)  # Error message if failed

    def __str__(self):
        return f"BackgroundTask(id={self.id}, task_id={self.task_id}, name={self.name}, status={self.status})"

    @property
    def is_completed(self) -> bool:
        """Check if task is completed (success or failure)"""
        return self.status in ["SUCCESS", "FAILURE"]

    @property
    def is_successful(self) -> bool:
        """Check if task completed successfully"""
        return self.status == "SUCCESS"

    @property
    def is_failed(self) -> bool:
        """Check if task failed"""
        return self.status == "FAILURE"

    @property
    def is_running(self) -> bool:
        """Check if task is currently running"""
        return self.status == "STARTED"

    @property
    def is_pending(self) -> bool:
        """Check if task is pending"""
        return self.status == "PENDING"
