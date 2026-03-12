from functools import wraps
from fastapi import HTTPException, Depends
from server.user.services.jwt_auth_service import jwt_auth
from server.user.enums.user_enums import UserTypeEnum


def admin_required():
    """Decorator to check if user has admin privileges"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Get user from jwt_auth dependency
            user_permissions = kwargs.get('user_permissions')
            if not user_permissions:
                raise HTTPException(status_code=401, detail="Authentication required")
            
            current_user = user_permissions.get("user")
            if not current_user:
                raise HTTPException(status_code=401, detail="User not found")
            
            # Check if user is admin
            if current_user.type_ != UserTypeEnum.admin:
                raise HTTPException(status_code=403, detail="Admin privileges required")
            
            return await func(*args, **kwargs)
        return wrapper
    return decorator


def get_admin_user(user_permissions=Depends(jwt_auth)):
    """Dependency to get admin user"""
    if not user_permissions:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    current_user = user_permissions.get("user")
    if not current_user:
        raise HTTPException(status_code=401, detail="User not found")
    
    # Check if user is admin
    if current_user.type_ != UserTypeEnum.admin:
        raise HTTPException(status_code=403, detail="Admin privileges required")
    
    return current_user
