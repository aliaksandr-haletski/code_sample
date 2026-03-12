import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from server.core.postgres.setup_db import get_session
from server.user.services.system_stats_service import SystemStatsService
from server.user.schemas.system_stats_schema import SystemStatsResponse
from server.user.services.jwt_auth_service import jwt_auth
from server.user.enums.user_enums import UserTypeEnum

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/", response_model=SystemStatsResponse)
async def get_system_stats(
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """
    Get system-wide statistics for admin dashboard.
    Only accessible by admin users.
    
    Returns:
    - SystemStatsResponse with aggregated statistics including:
      * Total users count
      * Total mentors count  
      * Total students count
      * Students with mentors count
      * Students without mentors count
      * Average session duration
      * Daily Active Users (DAU)
      * Weekly Active Users (WAU)
      * Total books, homeworks, messages count
    """
    try:
        current_user = user_permissions.get("user")
        
        # Check if user is admin
        if current_user.type_ != UserTypeEnum.admin:
            raise HTTPException(status_code=403, detail="Access denied. Admin privileges required.")
        
        # Get system statistics
        stats = await SystemStatsService.get_system_stats(session)
        
        return stats
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get system statistics: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to get system statistics")
