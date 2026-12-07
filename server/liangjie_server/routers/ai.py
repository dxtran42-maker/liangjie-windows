"""The Gemini key (kept in Windows Credential Manager) and today's AI usage."""

from fastapi import APIRouter, HTTPException, Request, Response, status
from pydantic import BaseModel, Field

from .. import gemini
from ..ai import KEY_NAME, ask, daily_limit, get_key, used_today
from ..deps import SessionDep, UserDep
from ..progress import user_settings
from ..secrets import ReadOnlyError

router = APIRouter(prefix="/ai", tags=["ai"])


class AiStatus(BaseModel):
    has_key: bool
    # The last four characters, so the learner can tell which key is stored.
    key_hint: str | None
    # False on the cloud server, where the key lives in the host's settings.
    key_editable: bool
    model: str
    models: list[str]
    daily_limit: int
    used_today: int


class KeyIn(BaseModel):
    key: str = Field(min_length=20, max_length=200, pattern=r"^[A-Za-z0-9_\-]+$")


def _status(request: Request, session, user) -> AiStatus:
    key = get_key(request)
    settings = user_settings(user)
    return AiStatus(has_key=bool(key), key_hint=key[-4:] if key else None, key_editable=not request.app.state.settings.cloud,
                    model=settings["ai_model"], models=gemini.MODELS,
                    daily_limit=daily_limit(request, user), used_today=used_today(session, user))


_READ_ONLY = HTTPException(status.HTTP_403_FORBIDDEN, detail="On the cloud server the Gemini key is set in the host's settings.")


@router.get("/status", response_model=AiStatus)
def ai_status(request: Request, user: UserDep, session: SessionDep) -> AiStatus:
    return _status(request, session, user)


@router.put("/key", response_model=AiStatus)
def set_key(body: KeyIn, request: Request, user: UserDep, session: SessionDep) -> AiStatus:
    try:
        request.app.state.secrets.set(KEY_NAME, body.key.strip())
    except ReadOnlyError:
        raise _READ_ONLY from None
    return _status(request, session, user)


@router.delete("/key", status_code=status.HTTP_204_NO_CONTENT)
def delete_key(request: Request, _: UserDep) -> Response:
    try:
        request.app.state.secrets.delete(KEY_NAME)
    except ReadOnlyError:
        raise _READ_ONLY from None
    return Response(status_code=status.HTTP_204_NO_CONTENT)


class CheckOut(BaseModel):
    reply: str


@router.post("/check", response_model=CheckOut)
def check_key(request: Request, user: UserDep, session: SessionDep) -> CheckOut:
    """One tiny request to prove the key and model work."""
    reply = ask(request, session, user, "check", "Reply with the two characters 你好 and nothing else.",
                [{"role": "user", "parts": [{"text": "Say hello."}]}])
    return CheckOut(reply=str(reply)[:40])
