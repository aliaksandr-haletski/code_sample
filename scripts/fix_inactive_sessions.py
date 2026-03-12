#!/usr/bin/env python3
"""
Script to manually close inactive user sessions that should have been closed by Celery task.

This script finds all active sessions (session_end is None) where last_activity
is older than SESSION_TIMEOUT_MINUTES and sets session_end to the last_activity time.
"""

import sys
import os
from datetime import datetime, timedelta

# Add the server directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'server'))

from sqlalchemy import select, and_
from server.core.postgres.setup_db import sync_session
from server.user.models.user import UserSession
from server.config import Settings


def fix_inactive_sessions():
    """Close inactive user sessions manually"""
    try:
        # Get settings
        settings = Settings()
        timeout_minutes = settings.SESSION_TIMEOUT_MINUTES
        
        # Calculate cutoff time
        cutoff_time = datetime.now() - timedelta(minutes=timeout_minutes)
        
        print(f"Looking for inactive sessions older than {cutoff_time} (timeout: {timeout_minutes} minutes)")
        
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
            
            print(f"Found {len(inactive_sessions)} inactive sessions to close")
            
            if not inactive_sessions:
                print("No inactive sessions found. All sessions are properly managed.")
                return
            
            closed_count = 0
            
            for user_session in inactive_sessions:
                print(f"Closing session {user_session.id} for user {user_session.user_id} "
                      f"(last_activity: {user_session.last_activity})")
                
                # Set session_end to last_activity time
                user_session.session_end = user_session.last_activity
                session.add(user_session)  # Mark object as modified
                closed_count += 1
            
            # Commit all changes
            session.commit()
            
            print(f"Successfully closed {closed_count} inactive sessions")
            
    except Exception as e:
        print(f"Error closing inactive sessions: {str(e)}")
        raise


if __name__ == "__main__":
    fix_inactive_sessions()
