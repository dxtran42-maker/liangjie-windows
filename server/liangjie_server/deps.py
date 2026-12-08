"""Request dependencies: database session and the signed-in user."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .models import User
from .security import read_token

_bearer = HTTPBearer(auto_error=False)


def get_session(request: Request) -> Iterator[Session]:
    with request.app.state.session_factory() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


def current_user(
    request: Request,
    session: SessionDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> User:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Please sign in again.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is not None:
        token = credentials.credentials
    else:
        # The phone app (cloud only): the sign-in lives in an HttpOnly cookie, which page
        # scripts cannot read. The custom header proves the request comes from the app's own
        # pages, since other sites cannot add it without the server's permission.
        token = web_token(request)
        if token is None:
            raise unauthorized
    user_id = read_token(token, request.app.state.secret)
    user = session.get(User, user_id) if user_id is not None else None
    if user is None:
        raise unauthorized
    return user


UserDep = Annotated[User, Depends(current_user)]

WEB_HEADER = "x-liangjie-web"
COOKIE = "lj_session"


def is_web(request: Request) -> bool:
    return request.app.state.settings.cloud and request.headers.get(WEB_HEADER) == "1"


def web_token(request: Request) -> str | None:
    if not is_web(request):
        return None
    return request.cookies.get(COOKIE) or None
