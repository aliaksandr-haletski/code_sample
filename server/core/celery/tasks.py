import logging
from celery import shared_task

from server.core.celery.openai_mapping import map_texts
from server.core.celery.send_email import send_email
from server.core.celery.open_mapping_verse_strong import enhance_verse_with_strongs
from server.core.celery.openai_mapping import create_simple_strongs_mapping
from server.book.models.book import Verse, VerseMapper, ReadingProgress, ChapterProgress, Chapter
from server.core.postgres.setup_db import sync_session
from server.user.models.user import UserSession, UserActivity, UserRetentionStats
from server.user.models.background_task import BackgroundTask
from server.config import Settings
from sqlalchemy import select, func, and_, or_
from datetime import date, datetime, timedelta

logger = logging.getLogger(__name__)



@shared_task(name="generate_all_verse_mappings")
def generate_all_verse_mappings(book_mapper_id: int) -> dict:
    """
    Celery task to generate verse mappings for all chapters in a book mapper.
    
    Args:
        book_mapper_id: ID of the BookMapper record
        
    Returns:
        Dict with summary of created mappings
    """
    from server.book.services.book_mapper_service import BookMapperService
    
    try:
        return BookMapperService.generate_all_verse_mappings_sync(book_mapper_id)
    except Exception as e:
        logger.error(f"Error in generate_all_verse_mappings task: {str(e)}", exc_info=True)
        return {
            "success": False,
            "error": str(e)
        }


@shared_task(name="send_email_task")
def send_email_task(recipient: str, subject: str, body: str, body_type: str = "plain"):
    """Task to send email via Celery"""
    try:
        result = send_email(recipient, subject, body, body_type)
        return result
    except Exception as e:
        return f"Failed to send mail: {str(e)}"


@shared_task(name="map_verses_and_save")
def map_verses_and_save(pk: int):
    """Map verses and save mapping for VerseMapper with given pk using sync database"""
   
    logger.info(f"Starting verse mapping task for VerseMapper pk: {pk}")

    with sync_session() as session:
        try:
            start_time = datetime.now()
            # Get VerseMapper by pk
            obj = session.get(VerseMapper, pk)
            if obj is None:
                error_msg = f"VerseMapper with pk {pk} not found"
                logger.error(error_msg)
                return error_msg
            
            # Check if we have both verse IDs
            from_verse_id = getattr(obj, "from_verse_id", None)
            to_verse_id = getattr(obj, "to_verse_id", None)
            
            if from_verse_id is None or to_verse_id is None:
                error_msg = f"VerseMapper {pk} missing from_verse_id or to_verse_id"
                logger.error(error_msg)
                return error_msg
            
            logger.info(f"Processing verse mapping: from_verse_id={from_verse_id}, to_verse_id={to_verse_id}")
            
            # Get source and target verses
            source_verse = session.get(Verse, from_verse_id)
            target_verse = session.get(Verse, to_verse_id)
            
            source_text = getattr(source_verse, "text", None)
            target_text = getattr(target_verse, "text", None)
            
            if not source_verse or not target_verse or not source_text or not target_text:
                error_msg = "Verse or text not found"
                logger.error(f"{error_msg} - source_verse: {source_verse is not None}, target_verse: {target_verse is not None}, source_text: {source_text is not None}, target_text: {target_text is not None}")
                return error_msg
            
            logger.info(f"Calling OpenAI mapping for texts: source='{str(source_text)[:50]}...', target='{str(target_text)[:50]}...'")
            
            # Call OpenAI mapping
            mapping_error_msg, mapping = map_texts(str(source_text), str(target_text))
            
            if mapping_error_msg:
                logger.error(mapping_error_msg)
                return mapping_error_msg

            # Check if mapping was successful
            if not mapping:
                error_msg = f"OpenAI mapping failed for VerseMapper {pk}, mapping_error_msg: {mapping_error_msg}"
                logger.error(error_msg)
                return error_msg
            
            logger.info(f"OpenAI mapping successful, saving to database for VerseMapper {pk}")
            
            # Find or create VerseMapper
            result = session.execute(
                select(VerseMapper).where(
                    VerseMapper.from_verse_id == from_verse_id,
                    VerseMapper.to_verse_id == to_verse_id
                )
            )
            verse_mapper = result.scalars().first()
            
            if verse_mapper:
                setattr(verse_mapper, "json_mapping", mapping)
                logger.info(f"Updated existing VerseMapper {verse_mapper.id}")
            else:
                verse_mapper = VerseMapper(
                    from_verse_id=from_verse_id,
                    to_verse_id=to_verse_id,
                    json_mapping=mapping
                )
                session.add(verse_mapper)
                logger.info(f"Created new VerseMapper for verses {from_verse_id} -> {to_verse_id}")
            
            session.commit()
            session.refresh(verse_mapper)
            
            time_spent = datetime.now() - start_time
            result = {
                "status": "SUCCESS",
                "verse_mapper": verse_mapper.id,
                "time_spent_seconds": time_spent.total_seconds(),
                "mapping_error_msg": mapping_error_msg
            }
            logger.info(f"Successfully completed verse mapping task for VerseMapper {verse_mapper.id}, time spent: {time_spent}")
            return result
            
        except Exception as e:
            session.rollback()
            error_msg = f"Error processing VerseMapper {pk}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return error_msg


@shared_task(name="map_verses_with_simple_strongs")
def map_verses_with_simple_strongs(pk: int):
    """Map verses using simple Strong's mapping for VerseMapper with given pk using sync database"""
   
    logger.info(f"Starting simple Strong's verse mapping task for VerseMapper pk: {pk}")

    with sync_session() as session:
        try:
            start_time = datetime.now()
            # Get VerseMapper by pk
            obj = session.get(VerseMapper, pk)
            if obj is None:
                error_msg = f"VerseMapper with pk {pk} not found"
                logger.error(error_msg)
                return error_msg
            
            # Check if we have both verse IDs
            from_verse_id = getattr(obj, "from_verse_id", None)
            to_verse_id = getattr(obj, "to_verse_id", None)
            
            if from_verse_id is None or to_verse_id is None:
                error_msg = f"VerseMapper {pk} missing from_verse_id or to_verse_id"
                logger.error(error_msg)
                return error_msg
            
            logger.info(f"Processing simple Strong's mapping: from_verse_id={from_verse_id}, to_verse_id={to_verse_id}")
            
            # Get source and target verses
            source_verse = session.get(Verse, from_verse_id)
            target_verse = session.get(Verse, to_verse_id)
            
            source_text = getattr(source_verse, "text", None)
            target_text = getattr(target_verse, "text", None)
            source_json_data = getattr(source_verse, "json_data", None)
            
            if not source_verse or not target_verse or not source_text or not target_text:
                error_msg = "Verse or text not found"
                logger.error(f"{error_msg} - source_verse: {source_verse is not None}, target_verse: {target_verse is not None}, source_text: {source_text is not None}, target_text: {target_text is not None}")
                return error_msg
            
            if not source_json_data:
                error_msg = f"Source verse {from_verse_id} has no json_data for Strong's mapping"
                logger.error(error_msg)
                return error_msg
            
            logger.info(f"Calling simple Strong's mapping for target text: '{str(target_text)[:50]}...'")
            
            # Call simple Strong's mapping
            mapping_error_msg, mapping = create_simple_strongs_mapping(source_json_data, str(target_text))
            
            if mapping_error_msg:
                logger.error(mapping_error_msg)
                return mapping_error_msg

            # Check if mapping was successful
            if not mapping:
                error_msg = f"Simple Strong's mapping failed for VerseMapper {pk}, mapping_error_msg: {mapping_error_msg}"
                logger.error(error_msg)
                return error_msg
            
            logger.info(f"Simple Strong's mapping successful, saving to database for VerseMapper {pk}")
            logger.info(f"Mapping result: {mapping}")
            
            # Find or create VerseMapper
            result = session.execute(
                select(VerseMapper).where(
                    VerseMapper.from_verse_id == from_verse_id,
                    VerseMapper.to_verse_id == to_verse_id
                )
            )
            verse_mapper = result.scalars().first()
            
            if verse_mapper:
                setattr(verse_mapper, "json_mapping", mapping)
                logger.info(f"Updated existing VerseMapper {verse_mapper.id}")
            else:
                verse_mapper = VerseMapper(
                    from_verse_id=from_verse_id,
                    to_verse_id=to_verse_id,
                    json_mapping=mapping
                )
                session.add(verse_mapper)
                logger.info(f"Created new VerseMapper for verses {from_verse_id} -> {to_verse_id}")
            
            session.commit()
            session.refresh(verse_mapper)
            
            time_spent = datetime.now() - start_time
            result = {
                "status": "SUCCESS",
                "verse_mapper": verse_mapper.id,
                "time_spent_seconds": time_spent.total_seconds(),
                "mapping_error_msg": mapping_error_msg,
                "strongs_mappings_count": len(mapping)
            }
            logger.info(f"Successfully completed simple Strong's mapping task for VerseMapper {verse_mapper.id}, time spent: {time_spent}, mappings: {len(mapping)}")
            return result
            
        except Exception as e:
            session.rollback()
            error_msg = f"Error processing VerseMapper {pk}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return error_msg


@shared_task(name="check_book_completion")
def check_book_completion(user_id: int, book_id: int):
    """
    Check if all chapters of a book are read and update ReadingProgress.is_completed accordingly.
    Uses the chapters_read_percentage property from ReadingProgress.
    
    Args:
        user_id: ID of the user
        book_id: ID of the book to check
        
    Returns:
        str: Result message
    """
    with sync_session() as session:
        try:
            # Get ReadingProgress for this user and book
            reading_progress = session.execute(
                select(ReadingProgress).where(
                    ReadingProgress.user_id == user_id,
                    ReadingProgress.book_id == book_id
                )
            ).scalar_one_or_none()
            
            if not reading_progress:
                return f"No ReadingProgress found for user {user_id} and book {book_id}"
            
            # Calculate percentage directly using sync session
            
            # Get total number of chapters in the book
            total_chapters_query = select(Chapter).where(Chapter.book_id == book_id)
            total_chapters_result = session.execute(total_chapters_query)
            total_chapters = total_chapters_result.scalars().all()
            total_count = len(total_chapters)
            
            if total_count == 0:
                return f"No chapters found for book {book_id}"
            
            # Get number of read chapters
            read_chapters_query = select(ChapterProgress).where(
                and_(
                    ChapterProgress.user_id == user_id,
                    ChapterProgress.book_id == book_id,
                    ChapterProgress.is_read == True
                )
            )
            read_chapters_result = session.execute(read_chapters_query)
            read_chapters = read_chapters_result.scalars().all()
            read_count = len(read_chapters)
            
            # Calculate percentage
            percentage = (read_count / total_count) * 100
            
            # Update ReadingProgress
            was_completed = reading_progress.is_completed
            reading_progress.is_completed = percentage >= 100.0
            
            session.commit()
            
            if reading_progress.is_completed and not was_completed:
                return f"Book {book_id} marked as completed for user {user_id} ({percentage:.1f}% chapters read)"
            elif not reading_progress.is_completed and was_completed:
                return f"Book {book_id} marked as not completed for user {user_id} ({percentage:.1f}% chapters read)"
            else:
                return f"Book {book_id} completion status unchanged for user {user_id} ({percentage:.1f}% chapters read)"
                
        except Exception as e:
            session.rollback()
            return f"Error checking book completion for user {user_id}, book {book_id}: {str(e)}"


@shared_task(name="calculate_session_daily_stats")
def calculate_session_daily_stats(target_date_str: str = None):
    """
    Calculate daily session statistics for a specific date.
    If no date is provided, calculates for yesterday.
    
    Args:
        target_date_str: Date string in YYYY-MM-DD format (optional, defaults to yesterday)
        
    Returns:
        str: Result message with statistics summary
    """
    try:
        # Parse target date
        if target_date_str:
            target_date = datetime.strptime(target_date_str, "%Y-%m-%d").date()
        else:
            target_date = date.today() - timedelta(days=1)
        
        # Don't allow calculating stats for future dates
        if target_date > date.today():
            return f"Cannot calculate statistics for future date: {target_date}"
        
        # Use sync session for Celery task
        with sync_session() as session:
            import statistics
            from server.user.models.user import UserSession, SessionDailyStats
            
            # Get all sessions that were active on the target date
            start_of_day = datetime.combine(target_date, datetime.min.time())
            end_of_day = datetime.combine(target_date, datetime.max.time())
            
            # Get sessions that were active on this date
            sessions_query = select(UserSession).where(
                and_(
                    UserSession.session_start <= end_of_day,
                    or_(
                        UserSession.session_end.is_(None),  # Still active
                        UserSession.session_end >= start_of_day  # Ended on or after start of day
                    )
                )
            )
            
            result = session.execute(sessions_query)
            sessions = result.scalars().all()
            
            # Calculate statistics
            total_sessions = len(sessions)
            completed_sessions = [s for s in sessions if s.session_end is not None]
            active_sessions = [s for s in sessions if s.session_end is None]
            
            # Calculate duration statistics for completed sessions
            durations = []
            for user_session in completed_sessions:
                if user_session.session_end:
                    duration = (user_session.session_end - user_session.session_start).total_seconds()
                    durations.append(int(duration))
            
            # Calculate statistics
            avg_duration = round(statistics.mean(durations), 0) if durations else None
            median_duration = statistics.median(durations) if durations else None
            min_duration = min(durations) if durations else None
            max_duration = max(durations) if durations else None
            
            # Count unique users
            unique_users = len(set(s.user_id for s in sessions))
            
            # Check if stats already exist for this date
            existing_stats = session.execute(
                select(SessionDailyStats).where(SessionDailyStats.date == target_date)
            ).scalar_one_or_none()
            
            if existing_stats:
                # Update existing stats
                existing_stats.total_sessions = total_sessions
                existing_stats.active_sessions = len(active_sessions)
                existing_stats.completed_sessions = len(completed_sessions)
                existing_stats.avg_session_duration = avg_duration
                existing_stats.median_session_duration = median_duration
                existing_stats.min_session_duration = min_duration
                existing_stats.max_session_duration = max_duration
                existing_stats.unique_users = unique_users
                
                session.commit()
                session.refresh(existing_stats)
                stats = existing_stats
            else:
                # Create new stats
                new_stats = SessionDailyStats(
                    date=target_date,
                    total_sessions=total_sessions,
                    active_sessions=len(active_sessions),
                    completed_sessions=len(completed_sessions),
                    avg_session_duration=avg_duration,
                    median_session_duration=median_duration,
                    min_session_duration=min_duration,
                    max_session_duration=max_duration,
                    unique_users=unique_users
                )
                
                session.add(new_stats)
                session.commit()
                session.refresh(new_stats)
                stats = new_stats
        
        return {
            "message": f"Statistics calculated successfully for {target_date}",
            "date": str(target_date),
            "total_sessions": stats.total_sessions,
            "completed_sessions": stats.completed_sessions,
            "unique_users": stats.unique_users,
            "avg_duration_minutes": round(stats.avg_session_duration / 60, 2) if stats.avg_session_duration else None,
            "median_duration_minutes": round(stats.median_session_duration / 60, 2) if stats.median_session_duration else None
        }
        
    except ValueError as e:
        return f"Invalid date format: {str(e)}. Use YYYY-MM-DD format."
    except Exception as e:
        return f"Error calculating session statistics for {target_date_str or 'yesterday'}: {str(e)}"


@shared_task(name="calculate_session_daily_stats_periodic")
def calculate_session_daily_stats_periodic():
    """
    Periodic task to calculate daily session statistics for yesterday.
    This task is scheduled to run daily at 1:00 AM.
    """
    return calculate_session_daily_stats()


@shared_task(name="calculate_session_daily_stats_last_30_days")
def calculate_session_daily_stats_last_30_days():
    """
    Calculate daily session statistics for the last 30 days.
    This task is used for manual recalculation from admin dashboard.
    """
    results = []
    today = date.today()
    
    for i in range(1, 31):  # Last 30 days (excluding today)
        target_date = today - timedelta(days=i)
        target_date_str = target_date.strftime("%Y-%m-%d")
        
        try:
            result = calculate_session_daily_stats(target_date_str)
            results.append({
                "date": target_date_str,
                "result": result
            })
        except Exception as e:
            results.append({
                "date": target_date_str,
                "error": str(e)
            })
    
    return {
        "message": "Recalculation completed for last 30 days",
        "results": results
    }


@shared_task(name="calculate_user_retention_daily")
def calculate_user_retention_daily(target_date_str: str = None):
    """
    Calculate user retention statistics for a specific date.
    If no date is provided, calculates for yesterday.
    
    Args:
        target_date_str: Date string in YYYY-MM-DD format (optional, defaults to yesterday)
        
    Returns:
        str: Result message with retention statistics summary
    """
    try:
        # Parse target date
        if target_date_str:
            target_date = datetime.strptime(target_date_str, "%Y-%m-%d").date()
        else:
            target_date = date.today() - timedelta(days=1)
        
        # Don't allow calculating stats for future dates
        if target_date > date.today():
            return f"Cannot calculate retention for future date: {target_date}"
        
        # Use sync session for Celery task
        with sync_session() as session:

            # Get users who first became active on target_date
            cohort_users_query = select(UserActivity.user_id).where(
                and_(
                    UserActivity.date == target_date,
                    UserActivity.is_active == True
                )
            ).distinct()
            
            cohort_result = session.execute(cohort_users_query)
            cohort_users = [row[0] for row in cohort_result.fetchall()]
            
            if not cohort_users:
                return f"No users found for cohort date: {target_date}"
            
            cohort_size = len(cohort_users)
            
            # Calculate retention rates
            retention_rates = {}
            
            for days in [1, 7, 30]:
                retention_date = target_date + timedelta(days=days)
                
                # Count users who were active on retention_date
                retained_users_query = select(func.count(UserActivity.user_id.distinct())).where(
                    and_(
                        UserActivity.user_id.in_(cohort_users),
                        UserActivity.date == retention_date,
                        UserActivity.is_active == True
                    )
                )
                
                retained_result = session.execute(retained_users_query)
                retained_count = retained_result.scalar() or 0
                
                # Calculate retention rate as percentage
                retention_rate = round((retained_count / cohort_size) * 100, 2) if cohort_size > 0 else 0.0
                retention_rates[f'day{days}'] = retention_rate
            
            # Check if stats already exist for this date
            existing_stats = session.execute(
                select(UserRetentionStats).where(UserRetentionStats.cohort_date == target_date)
            ).scalar_one_or_none()
            
            if existing_stats:
                # Update existing stats
                existing_stats.day1_retention_rate = retention_rates['day1']
                existing_stats.day7_retention_rate = retention_rates['day7']
                existing_stats.day30_retention_rate = retention_rates['day30']
                
                session.commit()
                session.refresh(existing_stats)
                stats = existing_stats
            else:
                # Create new stats
                new_stats = UserRetentionStats(
                    cohort_date=target_date,
                    day1_retention_rate=retention_rates['day1'],
                    day7_retention_rate=retention_rates['day7'],
                    day30_retention_rate=retention_rates['day30']
                )
                
                session.add(new_stats)
                session.commit()
                session.refresh(new_stats)
                stats = new_stats
            
            return f"Retention calculated for {target_date}: Cohort size: {cohort_size}, Day 1: {retention_rates['day1']}%, Day 7: {retention_rates['day7']}%, Day 30: {retention_rates['day30']}%"
            
    except Exception as e:
        logger.error(f"Failed to calculate retention for {target_date}: {e}", exc_info=True)
        return f"Error calculating retention for {target_date}: {str(e)}"


@shared_task(name="close_inactive_sessions")
def close_inactive_sessions():
    """
    Close inactive user sessions that have been inactive for more than the configured timeout.
    
    This task finds all active sessions (session_end is None) where last_activity
    is older than SESSION_TIMEOUT_MINUTES and sets session_end to the last_activity time.
    
    Returns:
        str: Summary of closed sessions
    """
    try:
        # Get settings
        settings = Settings()
        timeout_minutes = settings.SESSION_TIMEOUT_MINUTES
        
        # Calculate cutoff time
        cutoff_time = datetime.now() - timedelta(minutes=timeout_minutes)
        
        with sync_session() as session:
            # Find inactive sessions
            inactive_sessions_query = select(UserSession).where(
                and_(
                    UserSession.session_end.is_(None),  # Active sessions only
                    UserSession.last_activity < cutoff_time  # Older than timeout
                )
            )
            
            inactive_sessions_result = session.execute(inactive_sessions_query)
            inactive_sessions = inactive_sessions_result.scalars().all()
            
            closed_count = 0
            
            for user_session in inactive_sessions:
                # Set session_end to last_activity time
                user_session.session_end = user_session.last_activity
                closed_count += 1
            
            # Commit all changes
            session.commit()
            
            logger.info(f"Closed {closed_count} inactive sessions (timeout: {timeout_minutes} minutes)")
            
            return f"Closed {closed_count} inactive sessions (timeout: {timeout_minutes} minutes)"
            
    except Exception as e:
        logger.error(f"Error closing inactive sessions: {str(e)}", exc_info=True)
        return f"Error closing inactive sessions: {str(e)}"


@shared_task(name="cleanup_old_background_tasks")
def cleanup_old_background_tasks():
    """
    Clean up old background task records that are older than the configured cleanup period.
    
    This task finds all background tasks where created_at is older than 
    BACKGROUND_TASK_CLEANUP_DAYS and deletes them to keep the database clean.
    
    Returns:
        str: Summary of cleaned up tasks
    """
    try:
        # Get settings
        settings = Settings()
        cleanup_days = settings.BACKGROUND_TASK_CLEANUP_DAYS
        
        # Calculate cutoff time
        cutoff_time = datetime.now() - timedelta(days=cleanup_days)
        
        with sync_session() as session:
            # Find old background tasks
            old_tasks_query = select(BackgroundTask).where(
                BackgroundTask.created_at < cutoff_time
            )
            
            old_tasks_result = session.execute(old_tasks_query)
            old_tasks = old_tasks_result.scalars().all()
            
            deleted_count = 0
            
            for task in old_tasks:
                session.delete(task)
                deleted_count += 1
            
            # Commit all changes
            session.commit()
            
            logger.info(f"Cleaned up {deleted_count} old background tasks (older than {cleanup_days} days)")
            
            return f"Cleaned up {deleted_count} old background tasks (older than {cleanup_days} days)"
            
    except Exception as e:
        logger.error(f"Error cleaning up old background tasks: {str(e)}", exc_info=True)
        return f"Error cleaning up old background tasks: {str(e)}"


def clean_verse_json_data(json_data: dict) -> dict:
    """
    Clean the verse JSON data by removing unnecessary fields and formatting the data correctly.
    """

    
    if not json_data:
        return json_data
    
    new_json_data = {
        "chapter": json_data.get("chapter"),
        "verse": json_data.get("verse"),
        "text": json_data.get("text"),
        "phrases": []
    }
    
    phrases_data = json_data.get('phrases', [])
    
    # Handle both list and dict formats for phrases
    if isinstance(phrases_data, list):
        # If phrases is a list, iterate directly
        for phrase in phrases_data:
            new_json_data['phrases'].append({
                "phrase_number": phrase.get("phrase_number"),
                "text": phrase.get("text"),
                "words": []
            })
            for word in phrase.get("words", []):
                new_json_data['phrases'][-1]['words'].append({
                    "word_number": word.get("word_number"),
                    "text": word.get("text"),
                    "gloss": word.get("gloss")
                })
    elif isinstance(phrases_data, dict):
        # If phrases is a dict, iterate over values
        for phrase in phrases_data.values():
            new_json_data['phrases'].append({
                "phrase_number": phrase.get("phrase_number"),
                "text": phrase.get("text"),
                "words": []
            })
            for word in phrase.get("words", []):
                new_json_data['phrases'][-1]['words'].append({
                    "word_number": word.get("word_number"),
                    "text": word.get("text"),
                    "gloss": word.get("gloss")
                })

    return new_json_data

@shared_task(name="enhance_verse_with_strongs")
def enhance_verse_with_strongs_task(verse_id: int) -> dict:
    """
    Celery task to enhance a verse with Strong's numbers using OpenAI API.
    
    Args:
        verse_id: ID of the Verse record to enhance
        
    Returns:
        Dict with success status and result information
    """
    logger.info(f"Starting verse enhancement task for verse_id: {verse_id}")
    
    with sync_session() as session:
        try:
            start_time = datetime.now()
            
            # Get the verse
            verse = session.get(Verse, verse_id)
            if not verse:
                error_msg = f"Verse with ID {verse_id} not found"
                logger.error(error_msg)
                return {
                    "success": False,
                    "error": error_msg
                }
            
            # Check if verse has json_data
            if not verse.json_data:
                error_msg = f"Verse {verse_id} has no json_data to enhance"
                logger.error(error_msg)
                return {
                    "success": False,
                    "error": error_msg
                }
            
            # check if verse translation is bhsa
            if (
                verse.chapter and
                verse.chapter.book and
                verse.chapter.book.translation and
                verse.chapter.book.translation.code and
                verse.chapter.book.translation.code.lower() != "bhsa"
            ):            
                error_msg = "Verse is not in BHSA translation"
                logger.error(error_msg)
                return {
                    "success": False,
                    "error": error_msg
                }
            
            logger.info(f"Processing verse enhancement: verse_id={verse_id}, verse_name={verse.name}")
            
            cleaned_verse_json_data = clean_verse_json_data(verse.json_data)
            
            # Enhance the verse with Strong's numbers
            error_msg, enhanced_json = enhance_verse_with_strongs(cleaned_verse_json_data, original_json_data=verse.json_data)
            
            if error_msg:
                logger.error(f"Enhancement failed: {error_msg}")
                return {
                    "success": False,
                    "error": f"Enhancement failed: {error_msg}"
                }
            
            if not enhanced_json:
                error_msg = "No enhanced JSON data returned"
                logger.error(error_msg)
                return {
                    "success": False,
                    "error": error_msg
                }
            
            logger.info(f"OpenAI enhancement successful, saving to database for verse {verse_id}")
            logger.info(f"Enhanced JSON data before save: {enhanced_json}")
            
            # Update the verse with enhanced JSON data using direct SQL (more reliable)
            import json
            from sqlalchemy import text
            
            json_str = json.dumps(enhanced_json, ensure_ascii=False)
            update_query = text("UPDATE verse SET json_data = :json_data WHERE id = :verse_id")
            
            result = session.execute(update_query, {
                "json_data": json_str,
                "verse_id": verse_id
            })
            
            session.commit()
            logger.info(f"Session committed successfully using direct SQL")
            
            # Verify the data was actually saved by querying the database with a new session
            from sqlalchemy import select
            with sync_session() as verify_session:
                result = verify_session.execute(select(Verse).where(Verse.id == verse_id))
                saved_verse = result.scalar_one()
                logger.info(f"Verified saved data with new session: {saved_verse.json_data}")
            
            # Count words with Strong's numbers
            words_with_strongs = 0
            total_words = 0
            for phrase in enhanced_json.get('phrases', []):
                for word in phrase.get('words', []):
                    total_words += 1
                    if 'strong_id' in word:
                        words_with_strongs += 1
            
            time_spent = datetime.now() - start_time
            result = {
                "success": True,
                "verse_id": verse_id,
                "verse_name": verse.name,
                "words_with_strongs": words_with_strongs,
                "total_words": total_words,
                "time_spent_seconds": time_spent.total_seconds(),
                "message": f"Enhanced verse '{verse.name}' with Strong's numbers for {words_with_strongs}/{total_words} words"
            }
            
            logger.info(f"Successfully completed verse enhancement task for verse {verse_id}: {words_with_strongs}/{total_words} words enhanced")
            return result
            
        except Exception as e:
            session.rollback()
            error_msg = f"Error processing verse {verse_id}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return {
                "success": False,
                "error": error_msg
            }
        finally:
            session.close()


@shared_task(bind=True)
def create_morphological_mapping_task(self, verse_mapper_id: int):
    """
    Create json_mapping for VerseMapper based on morphological data from from_verse.json_data
    and map words by strong_id to to_verse.json_data
    """
    from server.book.models.book import VerseMapper, Verse
    from server.core.postgres.setup_db import sync_session
    
    logger.info(f"Starting morphological mapping task for VerseMapper {verse_mapper_id}")
    
    with sync_session() as session:
        try:
            # Get VerseMapper with related verses
            verse_mapper = session.query(VerseMapper).filter_by(id=verse_mapper_id).first()
            if not verse_mapper:
                error_msg = f"VerseMapper with ID {verse_mapper_id} not found"
                logger.error(error_msg)
                return {
                    "success": False,
                    "error": error_msg
                }
            
            # Get from_verse and to_verse with json_data
            from_verse = session.query(Verse).filter_by(id=verse_mapper.from_verse_id).first()
            to_verse = session.query(Verse).filter_by(id=verse_mapper.to_verse_id).first()
            
            if not from_verse or not from_verse.json_data:
                error_msg = f"From verse {verse_mapper.from_verse_id} not found or has no json_data"
                logger.error(error_msg)
                return {
                    "success": False,
                    "error": error_msg
                }
            
            if not to_verse or not to_verse.json_data:
                error_msg = f"To verse {verse_mapper.to_verse_id} not found or has no json_data"
                logger.error(error_msg)
                return {
                    "success": False,
                    "error": error_msg
                }
            
            logger.info(f"Processing mapping: from_verse {from_verse.id} -> to_verse {to_verse.id}")
            
            # Extract data from json_data
            from_data = from_verse.json_data
            to_data = to_verse.json_data
            
            # Create mapping based on strong_id
            json_mapping = {}
            mapped_words = 0
            total_from_words = 0
            
            # Process words from from_verse (support both phrase-based and direct word structures)
            from_words = []
            if 'phrases' in from_data:
                # BHSA structure with phrases
                for phrase in from_data.get('phrases', []):
                    from_words.extend(phrase.get('words', []))
            else:
                # KJV structure with direct words
                from_words = from_data.get('words', [])
            
            for word in from_words:
                total_from_words += 1
                
                # Get word data
                word_text = word.get('text', '')
                strong_id = word.get('strong_id')
                
                if not strong_id:
                    logger.debug(f"No strong_id for word '{word_text}' in from_verse")
                    continue
                
                # Find corresponding word in to_verse by strong_id
                target_word = None
                to_words = []
                if 'phrases' in to_data:
                    # BHSA structure with phrases
                    for to_phrase in to_data.get('phrases', []):
                        to_words.extend(to_phrase.get('words', []))
                else:
                    # KJV structure with direct words
                    to_words = to_data.get('words', [])
                
                for to_word in to_words:
                    if to_word.get('strong_id') == strong_id:
                        target_word = to_word
                        break
                
                if target_word:
                    # Create mapping entry
                    mapping_entry = {
                        "from_word": {
                            "text": word_text,
                            "strong_id": strong_id,
                            "lex": word.get('lex'),
                            "gloss": word.get('gloss'),
                            "pos": word.get('pos'),
                            "morphology": word.get('morphology', {}),
                            "phonetic": word.get('phonetic'),
                            "start": word.get('start'),
                            "end": word.get('end'),
                            "word_number": word.get('word_number')
                        },
                        "to_word": {
                            "text": target_word.get('text', ''),
                            "strong_id": strong_id,
                            "start": target_word.get('start'),
                            "end": target_word.get('end'),
                            "word_number": target_word.get('word_number')
                        },
                        "translation": word.get('gloss', '')  # Use gloss as translation
                    }
                    
                    json_mapping[strong_id] = mapping_entry
                    mapped_words += 1
                    logger.debug(f"Mapped {strong_id}: '{word_text}' -> '{target_word.get('text', '')}' (translation: '{word.get('gloss', '')}')")
                else:
                    logger.debug(f"No matching word found for strong_id {strong_id} in to_verse")
            
            # Update VerseMapper with new json_mapping
            verse_mapper.json_mapping = json_mapping
            session.commit()
            
            result = {
                "success": True,
                "verse_mapper_id": verse_mapper_id,
                "from_verse_id": from_verse.id,
                "to_verse_id": to_verse.id,
                "total_from_words": total_from_words,
                "mapped_words": mapped_words,
                "mapping_entries": len(json_mapping),
                "message": f"Created morphological mapping for {mapped_words}/{total_from_words} words"
            }
            
            logger.info(f"Successfully completed morphological mapping task for VerseMapper {verse_mapper_id}: {mapped_words}/{total_from_words} words mapped")
            return result
            
        except Exception as e:
            session.rollback()
            error_msg = f"Error processing VerseMapper {verse_mapper_id}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return {
                "success": False,
                "error": error_msg
            }
