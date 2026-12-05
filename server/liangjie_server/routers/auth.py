from datetime import UTC

from fastapi import APIRouter, HTTPException, Request, status
from sqlalchemy import func, select

from ..deps import SessionDep, UserDep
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


def _token(request: Request, user: User) -> TokenOut:
    token, expires_at = create_token(user.id, request.app.state.secret, request.app.state.settings.token_days)
    return TokenOut(access_token=token, expires_at=expires_at, user=user_out(user))


@router.get("/status", response_model=AuthStatus)
def auth_status(session: SessionDep) -> AuthStatus:
    return AuthStatus(has_users=(session.scalar(select(func.count(User.id))) or 0) > 0)


@router.post("/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def register(body: Registration, request: Request, session: SessionDep) -> TokenOut:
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
    return _token(request, user)


@router.post("/login", response_model=TokenOut)
def login(body: Credentials, request: Request, session: SessionDep) -> TokenOut:
    user = session.scalar(select(User).where(User.username == body.username.lower()))
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Wrong username or password.")
    return _token(request, user)


@router.post("/refresh", response_model=TokenOut)
def refresh(user: UserDep, request: Request) -> TokenOut:
    """Swap a valid sign-in for a fresh one, so daily use never times out."""
    return _token(request, user)


@router.post("/password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(body: PasswordChange, user: UserDep, session: SessionDep) -> None:
    if not verify_password(body.current_password, user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="The current password is wrong.")
    user.password_hash = hash_password(body.new_password)
    session.add(user)
    session.commit()
