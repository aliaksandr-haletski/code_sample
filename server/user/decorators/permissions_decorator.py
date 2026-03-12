from functools import wraps
from typing import Callable, Union

from fastapi import HTTPException, Response

from server.payment.services.permission_service import PermissionService


def permission_required(user_type):
    """
     Decorator for checking permission.
     Decorate a function like @permission_required(UserTypeEnum.user OR UserTypeEnum.admin)

    :param user_type: Takes value of UserTypeEnum for
    :param kwargs: Must contain user_permissions as key and value user object from db
    :return: HTTP response or HTTPException in case if user.type doesn't equal check_type.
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
            
            PermissionService(user=user).check_type_permission(user_type=user_type)
            res = await func(*args, **kwargs)
            return res

        return wrapper

    return decorator
