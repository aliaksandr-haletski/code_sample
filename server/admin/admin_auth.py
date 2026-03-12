from fastapi import HTTPException
from fastapi.requests import Request
from sqladmin.authentication import AuthenticationBackend
from starlette.responses import Response

from server.admin.utils.verify_password import verify_password
from server.core.postgres.setup_db import async_session
from server.user.mixins.user import UserCRUD
from server.user.services.token_service import TokenService


class AdminAuthBackend(AuthenticationBackend):
    async def login(self, request: Request) -> bool:
        async with async_session() as session:
            form = await request.form()
            username, password = form["username"], form["password"]

            user = await UserCRUD.get_user_by_email_or_phone(username, session)

            if not user or not verify_password(password, user.password):
                raise HTTPException(
                    status_code=400, detail="Incorrect email or password"
                )
            if user.type_ != "admin":
                raise HTTPException(status_code=400, detail="User is not an admin")

            access_token = await TokenService.encode_user_jwt(user)
            request.session.update({"token": access_token})

            return True

    async def logout(self, request: Request) -> bool:
        request.session.clear()
        return True

    async def authenticate(self, request: Request) -> Response | bool:
        token = request.session.get("token")
        if not token:
            return False
        return True


authentication_backend = AdminAuthBackend(secret_key="secret_key")
