from typing import Union

from fastapi import HTTPException

from server.user.enums.user_enums import UserTypeEnum
from server.user.models.user import User


class PermissionService:
    def __init__(self, user: User, check_activeness=True):
        self.user = user
        if check_activeness:
            self.check_active()

    def check_active(
        self,
        raise_exception: bool = True,
    ) -> Union[HTTPException, bool]:
        if not self.user.active:
            if raise_exception:
                self._return_exception(
                    raise_exception=True, error_text="Current user isn't activated"
                )
            return False
        return True

    def check_type_permission(
        self,
        user_type: UserTypeEnum,
        raise_exception: bool = True,
    ) -> Union[HTTPException, bool]:
        if self.user.type_ != user_type:
            if raise_exception:
                self._return_exception(
                    raise_exception=True,
                    error_text=f"Current user isn't {user_type.value}",
                )
            return False
        return True

    @staticmethod
    def _return_exception(
        error_text,
        raise_exception=False,
    ):
        if raise_exception:
            raise HTTPException(
                status_code=403,
                detail=error_text,
            )
        return False
