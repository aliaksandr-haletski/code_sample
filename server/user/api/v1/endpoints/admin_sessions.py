import logging
import time
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from server.core.postgres.setup_db import get_session
from server.user.services.admin_session_service import AdminSessionService
from server.user.schemas.admin_session_schema import CloseInactiveSessionsResponse, ClosedSessionInfo
from server.user.services.jwt_auth_service import jwt_auth
from server.user.enums.user_enums import UserTypeEnum

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/close-inactive-sessions", response_model=CloseInactiveSessionsResponse)
async def close_inactive_sessions(
    timeout_minutes: int = Query(None, ge=1, le=1440, description="Custom timeout in minutes (1-1440, uses config default if not provided)"),
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """
    Close inactive user sessions that have been inactive for more than the configured timeout.
    
    This endpoint finds all active sessions (session_end is None) where last_activity
    is older than SESSION_TIMEOUT_MINUTES and sets session_end to the last_activity time.
    
    Only accessible by admin users.
    
    Args:
        timeout_minutes: Custom timeout in minutes (optional, uses config default)
        
    Returns:
        CloseInactiveSessionsResponse with detailed information about closed sessions
    """
    start_time = time.time()
    
    try:
        current_user = user_permissions.get("user")
        
        # Check if user is admin
        if current_user.type_ != UserTypeEnum.admin:
            raise HTTPException(status_code=403, detail="Access denied. Admin privileges required.")
        
        # Close inactive sessions
        total_found, total_closed, closed_sessions = await AdminSessionService.close_inactive_sessions(
            db=session,
            timeout_minutes=timeout_minutes
        )
        
        # Calculate cutoff time for response
        from server.config import Settings
        settings = Settings()
        actual_timeout = timeout_minutes if timeout_minutes else settings.SESSION_TIMEOUT_MINUTES
        cutoff_time = datetime.now() - timedelta(minutes=actual_timeout)
        
        # Build response data
        closed_sessions_info = []
        for session_obj in closed_sessions:
            duration_seconds = AdminSessionService.calculate_session_duration(session_obj)
            closed_sessions_info.append(ClosedSessionInfo(
                session_id=session_obj.id,
                user_id=session_obj.user_id,
                session_start=session_obj.session_start,
                last_activity=session_obj.last_activity,
                session_end=session_obj.session_end,
                duration_seconds=duration_seconds
            ))
        
        execution_time = time.time() - start_time
        
        return CloseInactiveSessionsResponse(
            success=True,
            message=f"Successfully closed {total_closed} out of {total_found} inactive sessions",
            timeout_minutes=actual_timeout,
            cutoff_time=cutoff_time,
            total_found=total_found,
            total_closed=total_closed,
            closed_sessions=closed_sessions_info,
            execution_time_seconds=round(execution_time, 2)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to close inactive sessions: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to close inactive sessions: {str(e)}")


@router.get("/inactive-sessions-count")
async def get_inactive_sessions_count(
    timeout_minutes: int = Query(None, ge=1, le=1440, description="Custom timeout in minutes (1-1440, uses config default if not provided)"),
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """
    Get count of inactive sessions without closing them.
    
    Only accessible by admin users.
    
    Args:
        timeout_minutes: Custom timeout in minutes (optional, uses config default)
        
    Returns:
        Dict with count information
    """
    try:
        current_user = user_permissions.get("user")
        
        # Check if user is admin
        if current_user.type_ != UserTypeEnum.admin:
            raise HTTPException(status_code=403, detail="Access denied. Admin privileges required.")
        
        # Get settings
        from server.config import Settings
        settings = Settings()
        actual_timeout = timeout_minutes if timeout_minutes else settings.SESSION_TIMEOUT_MINUTES
        
        # Calculate cutoff time
        cutoff_time = datetime.now() - timedelta(minutes=actual_timeout)
        
        # Count inactive sessions
        from sqlalchemy import func
        count_query = select(func.count(UserSession.id)).where(
            and_(
                UserSession.session_end.is_(None),  # Active sessions only
                UserSession.last_activity < cutoff_time  # Older than timeout
            )
        )
        
        result = await session.execute(count_query)
        inactive_count = result.scalar()
        
        return {
            "success": True,
            "timeout_minutes": actual_timeout,
            "cutoff_time": cutoff_time,
            "inactive_sessions_count": inactive_count,
            "message": f"Found {inactive_count} inactive sessions older than {actual_timeout} minutes"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to count inactive sessions: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to count inactive sessions: {str(e)}")
