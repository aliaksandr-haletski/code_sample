from celery import Celery
from celery.signals import task_success, task_failure, task_prerun, task_sent, task_received
from .celery_config import CeleryConfig, CELERY_BEAT_SCHEDULE
from server.core.postgres.setup_db import sync_session
from server.user.models.background_task import BackgroundTask
from sqlalchemy import select


def create_celery_app():
    config = CeleryConfig()
    celery_app = Celery(
        __name__,
        broker=config.broker_url,
        backend=config.result_backend,
    )
    celery_app.config_from_object(config)
    # RedBeat will handle the schedule, but we can still set it for fallback
    celery_app.conf.beat_schedule = CELERY_BEAT_SCHEDULE
    celery_app.autodiscover_tasks(['server.core.celery'])
    return celery_app

celery = create_celery_app()

from server.core.celery import tasks


# Celery signal handlers for background task tracking
@task_sent.connect
def task_sent_handler(sender=None, task_id=None, task=None, args=None, kwargs=None, **kwds):
    """Handle task sent signal - create background task record"""
    
    if not task_id or not task:
        return
    
    try:
        with sync_session() as session:
            # Check if record already exists
            query = select(BackgroundTask).where(BackgroundTask.task_id == task_id)
            result = session.execute(query)
            existing_task = result.scalar_one_or_none()
            
            if not existing_task:
                background_task = BackgroundTask(
                    task_id=task_id,
                    name=task,
                    status="PENDING",
                    args={"args": args, "kwargs": kwargs} if args or kwargs else None
                )
                session.add(background_task)
                session.commit()
                print(f"Created background task record: {task_id} ({task})")
            else:
                print(f"Background task record already exists: {task_id}")
    except Exception as e:
        print(f"Error creating background task record for {task_id}: {e}")


@task_received.connect
def task_received_handler(sender=None, task_id=None, task=None, args=None, kwargs=None, **kwds):
    """Handle task received signal - ensure background task record exists"""
    
    if not task_id or not task:
        return
    
    try:
        with sync_session() as session:
            # Check if record already exists
            query = select(BackgroundTask).where(BackgroundTask.task_id == task_id)
            result = session.execute(query)
            existing_task = result.scalar_one_or_none()
            
            if not existing_task:
                background_task = BackgroundTask(
                    task_id=task_id,
                    name=task,
                    status="PENDING",
                    args={"args": args, "kwargs": kwargs} if args or kwargs else None
                )
                session.add(background_task)
                session.commit()
                print(f"Created background task record on received: {task_id} ({task})")
    except Exception as e:
        print(f"Error creating background task record on received for {task_id}: {e}")


@task_prerun.connect
def task_started_handler(sender=None, task_id=None, **kwargs):
    """Handle task started signal"""
    
    if not task_id:
        return
    
    try:
        with sync_session() as session:
            query = select(BackgroundTask).where(BackgroundTask.task_id == task_id)
            result = session.execute(query)
            background_task = result.scalar_one_or_none()
            
            if background_task:
                background_task.status = "STARTED"
                session.commit()
                print(f"Updated background task {task_id} status to STARTED")
    except Exception as e:
        print(f"Error updating task status to STARTED for {task_id}: {e}")


@task_success.connect
def task_success_handler(sender=None, result=None, **kwargs):
    """Handle task success signal"""
    
    task_id = sender.request.id if hasattr(sender, 'request') else None
    if not task_id:
        return
    
    try:
        with sync_session() as session:
            query = select(BackgroundTask).where(BackgroundTask.task_id == task_id)
            query_result = session.execute(query)
            background_task = query_result.scalar_one_or_none()
            
            if background_task:
                background_task.status = "SUCCESS"
                background_task.result = result
                session.commit()
                print(f"Updated background task {task_id} status to SUCCESS")
            else:
                # Create record if it doesn't exist (fallback for missed signals)
                background_task = BackgroundTask(
                    task_id=task_id,
                    name=sender.name if hasattr(sender, 'name') else "unknown_task",
                    status="SUCCESS",
                    result=result
                )
                session.add(background_task)
                session.commit()
                print(f"Created and set background task {task_id} status to SUCCESS (fallback)")
    except Exception as e:
        print(f"Error updating task status to SUCCESS for {task_id}: {e}")


@task_failure.connect
def task_failure_handler(sender=None, exception=None, traceback=None, **kwargs):
    """Handle task failure signal"""
    
    task_id = sender.request.id if hasattr(sender, 'request') else None
    if not task_id:
        return
    
    try:
        with sync_session() as session:
            query = select(BackgroundTask).where(BackgroundTask.task_id == task_id)
            query_result = session.execute(query)
            background_task = query_result.scalar_one_or_none()
            
            if background_task:
                background_task.status = "FAILURE"
                background_task.error = str(exception) if exception else "Unknown error"
                session.commit()
                print(f"Updated background task {task_id} status to FAILURE")
            else:
                # Create record if it doesn't exist (fallback for missed signals)
                background_task = BackgroundTask(
                    task_id=task_id,
                    name=sender.name if hasattr(sender, 'name') else "unknown_task",
                    status="FAILURE",
                    error=str(exception) if exception else "Unknown error"
                )
                session.add(background_task)
                session.commit()
                print(f"Created and set background task {task_id} status to FAILURE (fallback)")
    except Exception as e:
        print(f"Error updating task status to FAILURE for {task_id}: {e}")
