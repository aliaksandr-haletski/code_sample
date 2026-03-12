import logging
from typing import Optional, List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import and_, or_

from server.user.models.background_task import BackgroundTask

logger = logging.getLogger(__name__)


class BackgroundTaskService:
    """Service for managing background task records"""

    @staticmethod
    async def create_task(
        db: AsyncSession,
        task_id: str,
        name: str,
        args: Optional[Dict[str, Any]] = None
    ) -> BackgroundTask:
        """Create a new background task record"""
        background_task = BackgroundTask(
            task_id=task_id,
            name=name,
            status="PENDING",
            args=args
        )
        db.add(background_task)
        await db.commit()
        await db.refresh(background_task)
        
        logger.info(f"Created background task record: {task_id} ({name})")
        return background_task

    @staticmethod
    async def update_task_status(
        db: AsyncSession,
        task_id: str,
        status: str,
        result: Optional[Dict[str, Any]] = None,
        error: Optional[str] = None
    ) -> Optional[BackgroundTask]:
        """Update task status and result/error"""
        query = select(BackgroundTask).where(BackgroundTask.task_id == task_id)
        result_query = await db.execute(query)
        background_task = result_query.scalar_one_or_none()
        
        if not background_task:
            logger.warning(f"Background task not found for task_id: {task_id}")
            return None
        
        background_task.status = status
        if result is not None:
            background_task.result = result
        if error is not None:
            background_task.error = error
        
        await db.commit()
        await db.refresh(background_task)
        
        logger.info(f"Updated background task {task_id} status to {status}")
        return background_task

    @staticmethod
    async def get_task_by_id(
        db: AsyncSession,
        task_id: str
    ) -> Optional[BackgroundTask]:
        """Get background task by Celery task ID"""
        query = select(BackgroundTask).where(BackgroundTask.task_id == task_id)
        result = await db.execute(query)
        return result.scalar_one_or_none()

    @staticmethod
    async def get_task_by_id(
        db: AsyncSession,
        task_id: int
    ) -> Optional[BackgroundTask]:
        """Get background task by database ID"""
        query = select(BackgroundTask).where(BackgroundTask.id == task_id)
        result = await db.execute(query)
        return result.scalar_one_or_none()

    @staticmethod
    async def get_tasks_by_status(
        db: AsyncSession,
        status: str,
        limit: int = 100
    ) -> List[BackgroundTask]:
        """Get tasks by status"""
        query = select(BackgroundTask).where(
            BackgroundTask.status == status
        ).order_by(BackgroundTask.created_at.desc()).limit(limit)
        result = await db.execute(query)
        return result.scalars().all()

    @staticmethod
    async def get_tasks_by_name(
        db: AsyncSession,
        name: str,
        limit: int = 100
    ) -> List[BackgroundTask]:
        """Get tasks by name"""
        query = select(BackgroundTask).where(
            BackgroundTask.name == name
        ).order_by(BackgroundTask.created_at.desc()).limit(limit)
        result = await db.execute(query)
        return result.scalars().all()

    @staticmethod
    async def get_recent_tasks(
        db: AsyncSession,
        limit: int = 50
    ) -> List[BackgroundTask]:
        """Get recent tasks"""
        query = select(BackgroundTask).order_by(
            BackgroundTask.created_at.desc()
        ).limit(limit)
        result = await db.execute(query)
        return result.scalars().all()

    @staticmethod
    async def get_failed_tasks(
        db: AsyncSession,
        limit: int = 50
    ) -> List[BackgroundTask]:
        """Get failed tasks"""
        return await BackgroundTaskService.get_tasks_by_status(db, "FAILURE", limit)

    @staticmethod
    async def get_running_tasks(
        db: AsyncSession
    ) -> List[BackgroundTask]:
        """Get currently running tasks"""
        return await BackgroundTaskService.get_tasks_by_status(db, "STARTED")

    @staticmethod
    async def get_pending_tasks(
        db: AsyncSession
    ) -> List[BackgroundTask]:
        """Get pending tasks"""
        return await BackgroundTaskService.get_tasks_by_status(db, "PENDING")

    @staticmethod
    async def cleanup_old_tasks(
        db: AsyncSession,
        days_old: int = 30
    ) -> int:
        """Clean up old completed tasks"""
        from datetime import datetime, timezone, timedelta
        
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=days_old)
        
        query = select(BackgroundTask).where(
            and_(
                BackgroundTask.status.in_(["SUCCESS", "FAILURE"]),
                BackgroundTask.updated_at < cutoff_date
            )
        )
        result = await db.execute(query)
        old_tasks = result.scalars().all()
        
        count = len(old_tasks)
        for task in old_tasks:
            await db.delete(task)
        
        await db.commit()
        
        if count > 0:
            logger.info(f"Cleaned up {count} old background tasks")
        
        return count
