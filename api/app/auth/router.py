from fastapi import APIRouter, Response

from app.auth.const import SESSION_COOKIE
from app.auth.generator import GoogleTokenError, GoogleUnavailableError, verify_google_id_token
from app.auth.handler import AuthConfigOut, DevLoginIn, GoogleLoginIn, UserOut
from app.auth.service import get_or_create_user, issue_session_token
from app.config import Settings
from app.deps import CurrentUserDep, SessionDep, SettingsDep
from app.errors import AppError, ErrorCode
from app.models import User

router = APIRouter(tags=["auth"])


def _set_session_cookie(response: Response, user: User, settings: Settings) -> None:
    token = issue_session_token(user.id, settings.secret_key, settings.session_days)
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=settings.session_days * 24 * 3600,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        path="/",
    )


@router.get("/auth/config", response_model=AuthConfigOut)
async def auth_config(settings: SettingsDep) -> AuthConfigOut:
    return AuthConfigOut(google_client_id=settings.google_client_id or None, dev_login=settings.is_dev)


@router.post("/auth/google", response_model=UserOut)
async def google_login(body: GoogleLoginIn, response: Response, session: SessionDep, settings: SettingsDep) -> User:
    if not settings.google_client_id:
        raise AppError(ErrorCode.UPSTREAM_UNAVAILABLE, "Sign in with Google isn't set up on this server.")
    try:
        identity = await verify_google_id_token(body.credential, settings.google_client_id)
    except GoogleUnavailableError:
        raise AppError(ErrorCode.UPSTREAM_UNAVAILABLE, "Couldn't reach Google. Try again.") from None
    except GoogleTokenError:
        raise AppError(ErrorCode.UNAUTHORIZED, "Google sign-in failed. Try again.") from None
    user = await get_or_create_user(session, identity.email, identity.name)
    _set_session_cookie(response, user, settings)
    return user


@router.post("/auth/dev-login", response_model=UserOut)
async def dev_login(body: DevLoginIn, response: Response, session: SessionDep, settings: SettingsDep) -> User:
    if not settings.is_dev:
        raise AppError(ErrorCode.NOT_FOUND, "Not found.")
    user = await get_or_create_user(session, body.email, body.display_name)
    _set_session_cookie(response, user, settings)
    return user


@router.post("/auth/logout", status_code=204)
async def logout(response: Response, settings: SettingsDep) -> None:
    response.delete_cookie(SESSION_COOKIE, path="/", httponly=True, samesite="lax", secure=settings.cookie_secure)


@router.get("/me", response_model=UserOut)
async def me(user: CurrentUserDep) -> User:
    return user
