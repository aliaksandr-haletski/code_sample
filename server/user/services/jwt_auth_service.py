from typing import Dict, Union

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from server.config import SettingsJWT
from server.core.postgres.setup_db import get_session
from server.user.models.user import User
from server.user.services.token_service import TokenService

ts = TokenService()
settings = SettingsJWT()


class JWTAuth(HTTPBearer):
    @staticmethod
    async def get_current_user_permissions(
        token: str, session: AsyncSession
    ) -> Dict[str, Union[User, int, bool]]:
        try:
            user_permissions = await ts.decode_user_jwt(
                token=token,
                session=session,
            )
        except HTTPException:
            raise HTTPException(status_code=401, detail="Unauthorized")

        return user_permissions

    async def __call__(
        self, request: Request, session: AsyncSession = Depends(get_session)
    ) -> Dict[str, Union[User, int, bool]]:
        """
         JWT AUTH
        :return: dict with keys:
        1)user is a User object from db
        """
        credentials = await super(JWTAuth, self).__call__(request)

        if not credentials:
            raise HTTPException(status_code=403, detail="Invalid authorization code.")
        if credentials.scheme != "Bearer":
            raise HTTPException(status_code=403, detail="Invalid credentials scheme.")
        user_permission = await self.get_current_user_permissions(
            credentials.credentials, session
        )
        return user_permission


jwt_auth = JWTAuth()
