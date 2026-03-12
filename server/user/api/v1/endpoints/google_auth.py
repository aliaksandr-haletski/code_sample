from fastapi import APIRouter, HTTPException
from starlette.requests import Request
from starlette.responses import RedirectResponse

from server.user.settings import google_auth_settings, oauth

router = APIRouter()


@router.get("/auth/login")
async def login(request: Request):
    redirect_uri = google_auth_settings.GOOGLE_REDIRECT_URI
    return await oauth.google.authorize_redirect(request, redirect_uri)


@router.route("/auth/callback")
async def auth_callback(request: Request):
    token = await oauth.google.authorize_access_token(request)
    user = await oauth.google.parse_id_token(request, token)
    request.session["user"] = dict(user)
    return RedirectResponse(url="/")


@router.get("/auth/logout")
async def logout(request: Request):
    request.session.pop("user", None)
    return RedirectResponse(url="/")


@router.get("/me")
async def me(request: Request):
    user = request.session.get("user")
    if user:
        return user
    raise HTTPException(status_code=401, detail="Not authenticated")


@router.get("/")
async def index(request: Request):
    user = request.session.get("user")
    if user:
        return f"Hello, {user['name']}!"
    return "Hello, you are not logged in. <a href='/auth/login'>Login with Google</a>"
