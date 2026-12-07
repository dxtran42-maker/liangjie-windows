import hmac
from datetime import UTC

from fastapi import APIRouter, HTTPException, Request, Response, status
from sqlalchemy import func, select

from ..deps import COOKIE, SessionDep, UserDep, is_web
from ..models import User
from ..schemas import DEFAULT_SETTINGS, AuthStatus, Credentials, PasswordChange, Registration, StudySettings, TokenOut, UserOut
from ..security import create_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


def user_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        username=user.username,
        display_name=user.display_name,
        settings=StudySettings.model_validate({**DEFAULT_SETTINGS, **(user.settings or {})}),
        # SQLite hands back naive datetimes; they are stored in UTC.
        created_at=user.created_at if user.created_at.tzinfo else user.created_at.replace(tzinfo=UTC),
    )


WEB_TOKEN = "cookie"  # what the phone app sees instead of the token, which stays in the cookie


def set_session_cookie(response: Response, token: str, days: int) -> None:
    response.set_cookie(COOKIE, token, max_age=days * 86400, httponly=True, secure=True, samesite="strict", path="/")


def _token(request: Request, user: User, response: Response | None = None) -> TokenOut:
    days = request.app.state.settings.token_days
    token, expires_at = create_token(user.id, request.app.state.secret, days)
    if response is not None and is_web(request):
        set_session_cookie(response, token, days)
        token = WEB_TOKEN
    return TokenOut(access_token=token, expires_at=expires_at, user=user_out(user))


def _has_users(session) -> bool:
    return (session.scalar(select(func.count(User.id))) or 0) > 0


def _can_register(request: Request, session) -> bool:
    settings = request.app.state.settings
    if not settings.cloud:
        return True
    # The cloud server holds one learner's account and is on the open internet.
    return bool(settings.setup_code) and not _has_users(session)


@router.get("/status", response_model=AuthStatus)
def auth_status(request: Request, session: SessionDep) -> AuthStatus:
    return AuthStatus(has_users=_has_users(session), can_register=_can_register(request, session),
                      cloud=request.app.state.settings.cloud)


@router.post("/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def register(body: Registration, request: Request, response: Response, session: SessionDep) -> TokenOut:
    settings = request.app.state.settings
    if settings.cloud:
        if not _can_register(request, session):
            raise HTTPException(status.HTTP_403_FORBIDDEN, detail="This server does not take new accounts.")
        guard = request.app.state.login_guard
        if guard.locked_for("#setup"):
            raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many wrong setup codes. Wait 15 minutes and try again.")
        if not hmac.compare_digest((body.setup_code or "").encode(), settings.setup_code.encode()):
            guard.failed("#setup")
            raise HTTPException(status.HTTP_403_FORBIDDEN, detail="The setup code is wrong.")
    username = body.username.lower()
    if session.scalar(select(User).where(User.username == username)) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="That username is taken.")
    user = User(
        username=username,
        password_hash=hash_password(body.password),
        display_name=body.display_name.strip(),
        settings=dict(DEFAULT_SETTINGS),
    )
    session.add(user)
    session.commit()
    return _token(request, user, response)


@router.post("/login", response_model=TokenOut)
def login(body: Credentials, request: Request, response: Response, session: SessionDep) -> TokenOut:
    username = body.username.lower()
    guard = request.app.state.login_guard
    wait = guard.locked_for(username)
    if wait:
        minutes = (wait + 59) // 60
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, headers={"Retry-After": str(wait)},
                            detail=f"Too many wrong passwords. Try again in {minutes} minute{'s' if minutes != 1 else ''}.")
    user = session.scalar(select(User).where(User.username == username))
    if user is None or not verify_password(body.password, user.password_hash):
        guard.failed(username)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Wrong username or password.")
    guard.succeeded(username)
    return _token(request, user, response)


@router.post("/refresh", response_model=TokenOut)
def refresh(user: UserDep, request: Request, response: Response) -> TokenOut:
    """Swap a valid sign-in for a fresh one, so daily use never times out."""
    return _token(request, user, response)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response) -> None:
    """Forget the phone app's sign-in cookie. (The PC app simply forgets its token.)"""
    response.delete_cookie(COOKIE, path="/", secure=True, httponly=True, samesite="strict")


@router.post("/password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(body: PasswordChange, user: UserDep, session: SessionDep) -> None:
    if not verify_password(body.current_password, user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="The current password is wrong.")
    user.password_hash = hash_password(body.new_password)
    session.add(user)
    session.commit()
