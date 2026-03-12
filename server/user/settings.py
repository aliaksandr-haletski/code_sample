from authlib.integrations.starlette_client import OAuth

from server.config import GoogleAuthSettings

google_auth_settings = GoogleAuthSettings()

oauth = OAuth()
oauth.register(
    name="google",
    client_id=google_auth_settings.GOOGLE_CLIENT_ID,
    client_secret=google_auth_settings.GOOGLE_CLIENT_SECRET,
    authorize_url="https://accounts.google.com/o/oauth2/auth",
    authorize_params=None,
    access_token_url="https://accounts.google.com/o/oauth2/token",
    access_token_params=None,
    refresh_token_url=None,
    redirect_uri=google_auth_settings.GOOGLE_REDIRECT_URI,
    client_kwargs={"scope": "openid profile email"},
)
