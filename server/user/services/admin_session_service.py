import logging
from datetime import datetime, timedelta
from typing import List, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from server.user.models.user import UserSession
from server.config import Settings

logger = logging.getLogger(__name__)


class AdminSessionService:
    """Service for admin operations on user sessions"""
    
    @staticmethod
    async def close_inactive_sessions(
        db: AsyncSession,
        timeout_minutes: int = None
    ) -> Tuple[int, int, List[UserSession]]:
        """
        Close inactive user sessions that have been inactive for more than the configured timeout.
        
        Args:
            db: Database session
            timeout_minutes: Custom timeout in minutes (uses config default if None)
            
        Returns:
            Tuple of (total_found, total_closed, closed_sessions_list)
        """
        try:
            # Get settings
            settings = Settings()
            if timeout_minutes is None:
                timeout_minutes = settings.SESSION_TIMEOUT_MINUTES
            
            # Calculate cutoff time
            cutoff_time = datetime.now() - timedelta(minutes=timeout_minutes)
            
            logger.info(f"Admin closing inactive sessions older than {cutoff_time} (timeout: {timeout_minutes} minutes)")
            
            # Find inactive sessions
            inactive_sessions_query = select(UserSession).where(
                and_(
                    UserSession.session_end.is_(None),  # Active sessions only
                    UserSession.last_activity < cutoff_time  # Older than timeout
                )
            )
            
            inactive_sessions_result = await db.execute(inactive_sessions_query)
            inactive_sessions = inactive_sessions_result.scalars().all()
            
            total_found = len(inactive_sessions)
            logger.info(f"Found {total_found} inactive sessions to close")
            
            closed_sessions = []
            
            for user_session in inactive_sessions:
                # Set session_end to last_activity time
                user_session.session_end = user_session.last_activity
                closed_sessions.append(user_session)
            
            # Commit all changes
            await db.commit()
            
            # Refresh all objects to get updated data
            for session in closed_sessions:
                await db.refresh(session)
            
            logger.info(f"Successfully closed {len(closed_sessions)} inactive sessions")
            
            return total_found, len(closed_sessions), closed_sessions
            
        except Exception as e:
            logger.error(f"Error closing inactive sessions: {str(e)}", exc_info=True)
            await db.rollback()
            raise
    
    @staticmethod
    def calculate_session_duration(session: UserSession) -> int:
        """Calculate session duration in seconds"""
        if session.session_end is None:
            return 0
        duration = session.session_end - session.session_start
        return int(duration.total_seconds())
