from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from typing import Optional
from datetime import datetime, timedelta

from server.user.models.user import UserSession


class UserSessionService:
    """Service for managing user sessions and keep-alive functionality"""
    
    # Default settings (can be moved to config later)
    KEEP_ALIVE_TIMEOUT_MINUTES = 5  # 5 minutes timeout for keep-alive
    
    @staticmethod
    async def get_active_session(
        db: AsyncSession,
        user_id: int
    ) -> Optional[UserSession]:
        """Get active session for user (session_end is null)"""
        result = await db.execute(
            select(UserSession)
            .where(
                and_(
                    UserSession.user_id == user_id,
                    UserSession.session_end.is_(None)
                )
            )
            .order_by(UserSession.last_activity.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def create_new_session(
        db: AsyncSession,
        user_id: int
    ) -> UserSession:
        """Create a new session for user"""
        now = datetime.now()
        new_session = UserSession(
            user_id=user_id,
            session_start=now,
            last_activity=now,
            session_end=None
        )
        db.add(new_session)
        await db.commit()
        await db.refresh(new_session)
        return new_session
    
    @staticmethod
    async def close_session(
        db: AsyncSession,
        session: UserSession
    ) -> UserSession:
        """Close existing session by setting session_end to last_activity"""
        session.session_end = session.last_activity
        await db.commit()
        await db.refresh(session)
        return session
    
    @staticmethod
    async def update_session_activity(
        db: AsyncSession,
        session: UserSession
    ) -> UserSession:
        """Update last_activity for existing session"""
        session.last_activity = datetime.now()
        await db.commit()
        await db.refresh(session)
        return session
    
    @staticmethod
    async def keep_alive(
        db: AsyncSession,
        user_id: int,
        timeout_minutes: Optional[int] = None
    ) -> dict:
        """
        Keep-alive mechanism for user sessions
        
        Logic:
        1. Find active session (session_end is null)
        2. If no active session - create new one
        3. If active session exists:
           - If last_activity is within timeout - update last_activity
           - If last_activity is older than timeout - close current session and create new one
        
        Returns:
            dict with session info and action taken
        """
        if timeout_minutes is None:
            timeout_minutes = UserSessionService.KEEP_ALIVE_TIMEOUT_MINUTES
        
        # Find active session
        active_session = await UserSessionService.get_active_session(db, user_id)
        
        if not active_session:
            # No active session - create new one
            new_session = await UserSessionService.create_new_session(db, user_id)
            return {
                "action": "created_new_session",
                "session_id": new_session.id,
                "session_start": new_session.session_start,
                "last_activity": new_session.last_activity,
                "is_active": True
            }
        
        # Check if last activity is within timeout
        timeout_threshold = datetime.now() - timedelta(minutes=timeout_minutes)
        
        if active_session.last_activity >= timeout_threshold:
            # Session is still active - update last_activity
            updated_session = await UserSessionService.update_session_activity(db, active_session)
            return {
                "action": "updated_activity",
                "session_id": updated_session.id,
                "session_start": updated_session.session_start,
                "last_activity": updated_session.last_activity,
                "is_active": True
            }
        else:
            # Session is expired - close current and create new one
            closed_session = await UserSessionService.close_session(db, active_session)
            new_session = await UserSessionService.create_new_session(db, user_id)
            return {
                "action": "session_expired_created_new",
                "closed_session_id": closed_session.id,
                "closed_session_end": closed_session.session_end,
                "new_session_id": new_session.id,
                "new_session_start": new_session.session_start,
                "last_activity": new_session.last_activity,
                "is_active": True
            }
    
    @staticmethod
    async def get_user_sessions(
        db: AsyncSession,
        user_id: int,
        limit: Optional[int] = None
    ) -> list[UserSession]:
        """Get user sessions (active and closed)"""
        query = select(UserSession).where(
            UserSession.user_id == user_id
        ).order_by(UserSession.session_start.desc())
        
        if limit:
            query = query.limit(limit)
        
        result = await db.execute(query)
        return result.scalars().all()
    
    @staticmethod
    async def close_all_user_sessions(
        db: AsyncSession,
        user_id: int
    ) -> int:
        """Close all active sessions for user (useful for logout)"""
        result = await db.execute(
            select(UserSession).where(
                and_(
                    UserSession.user_id == user_id,
                    UserSession.session_end.is_(None)
                )
            )
        )
        active_sessions = result.scalars().all()
        
        closed_count = 0
        for session in active_sessions:
            await UserSessionService.close_session(db, session)
            closed_count += 1
        
        return closed_count
