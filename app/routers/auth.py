"""
Login: POST /auth/login returns JWT.
GET /auth/me validates Bearer token and returns current user (sub).
Credentials use AUTH_USERNAME and AUTH_PASSWORD (or AUTH_PASSWORD_HASH).
"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.application import auth as auth_app
from app.auth_jwt import get_current_user
from app.errors import api_error

router = APIRouter(prefix="/auth", tags=["Auth"])


class LoginRequest(BaseModel):
    username: str
    password: str


@router.post("/login")
def login(data: LoginRequest):
    """
    Authenticate with username and password. Returns JWT access token.
    Configure AUTH_USERNAME and AUTH_PASSWORD (or AUTH_PASSWORD_HASH) in .env.
    """
    try:
        return auth_app.login(data.username, data.password)
    except auth_app.AuthNotConfiguredError:
        raise api_error(
            status_code=503,
            code="AUTH_NOT_CONFIGURED",
            message=(
                "Login not configured. Set AUTH_USERNAME and AUTH_PASSWORD "
                "(or AUTH_PASSWORD_HASH) in .env."
            ),
            details=None,
        )
    except auth_app.InvalidCredentialsError:
        raise api_error(
            status_code=401,
            code="INVALID_CREDENTIALS",
            message="Invalid username or password.",
            details=None,
        )


@router.get("/me")
def me(user: dict = Depends(get_current_user)):
    """
    Validate Bearer token and return current user.
    Returns 200 with {"sub": "username"} or 401 if token is missing/invalid/expired.
    """
    return auth_app.me_response(user["sub"])


@router.post("/refresh")
def refresh(user: dict = Depends(get_current_user)):
    """
    Issue a new access token while the current one is still valid.
    Returns the same shape as login: access_token, token_type, expires_in.
    """
    return auth_app.refresh_response(user["sub"])
