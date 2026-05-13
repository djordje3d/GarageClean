"""Auth use cases (env credentials + JWT issuance)."""

import app.config as app_config
from app.auth_jwt import create_token


class AuthNotConfiguredError(Exception):
    pass


class InvalidCredentialsError(Exception):
    pass


def verify_password(plain: str) -> bool:
    if app_config.AUTH_PASSWORD_HASH:
        from passlib.context import CryptContext

        ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
        return ctx.verify(plain, app_config.AUTH_PASSWORD_HASH)
    if app_config.AUTH_PASSWORD is not None:
        return plain == app_config.AUTH_PASSWORD
    return False


def login(username: str, password: str) -> dict:
    if not app_config.AUTH_USERNAME:
        raise AuthNotConfiguredError
    if username != app_config.AUTH_USERNAME or not verify_password(password):
        raise InvalidCredentialsError
    access_token = create_token(username)
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": app_config.JWT_EXPIRE_MINUTES * 60,
        "preferred_language": app_config.AUTH_PREFERRED_LANGUAGE,
    }


def me_response(sub: str) -> dict:
    return {"sub": sub, "preferred_language": app_config.AUTH_PREFERRED_LANGUAGE}


def refresh_response(sub: str) -> dict:
    access_token = create_token(sub)
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": app_config.JWT_EXPIRE_MINUTES * 60,
    }
