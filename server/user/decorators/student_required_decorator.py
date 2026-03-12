from functools import wraps
from typing import Callable, Union

from fastapi import HTTPException, Response
from sqlalchemy.ext.asyncio import AsyncSession


def student_required():
    """
    Decorator for checking if user is a student (has a mentor).
    Decorate a function like @student_required()

    :param kwargs: Must contain user_permissions as key and value user object from db
    :return: HTTP response or HTTPException in case if user is not a student.
    """

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(
            *args, **kwargs
        ) -> Union[HTTPException, Response, ValueError]:
            user_permissions = kwargs.get("user_permissions", {})
            user = user_permissions.get("user")
            
            if not user:
                raise HTTPException(status_code=401, detail="User not found")
            
            # Try to get session from different possible parameter names
            session = kwargs.get("session") or kwargs.get("db")
            
            if not session:
                raise HTTPException(status_code=500, detail="Database session not available")
            
            # Check if user is a student using the service method
            from server.user.services.user_service import UserService
            is_student = await UserService.check_user_is_student(user, session)
            
            if not is_student:
                raise HTTPException(
                    status_code=403, 
                    detail="Only students (users with mentors) can perform this action"
                )
            
            res = await func(*args, **kwargs)
            return res

        return wrapper

    return decorator 