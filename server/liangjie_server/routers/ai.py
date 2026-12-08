"""Which AI the tutor uses: the free model on this PC (Ollama) or Gemini with the learner's key
(kept in Windows Credential Manager), plus today's Gemini usage and the local model download."""

from fastapi import APIRouter, HTTPException, Request, Response, status
from pydantic import BaseModel, Field

from typing import Literal

from .. import gemini, machine
from ..ai import KEY_NAME, ask, daily_limit, get_key, local_client, local_model, provider_for, used_today
from ..ollama import DOWNLOAD_PAGE, PullJob, same_model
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
    provider: Literal["auto", "local", "gemini"]
    local_model: str


class KeyIn(BaseModel):
    key: str = Field(min_length=20, max_length=200, pattern=r"^[A-Za-z0-9_\-]+$")


def _status(request: Request, session, user) -> AiStatus:
    key = get_key(request)
    settings = user_settings(user)
    cloud = request.app.state.settings.cloud
    return AiStatus(has_key=bool(key), key_hint=key[-4:] if key else None, key_editable=not cloud,
                    model=settings["ai_model"], models=gemini.MODELS,
                    daily_limit=daily_limit(request, user), used_today=used_today(session, user),
                    provider=provider_for(request, user), local_model="" if cloud else local_model(user))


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
    provider: str


@router.post("/check", response_model=CheckOut)
def check_key(request: Request, user: UserDep, session: SessionDep) -> CheckOut:
    """One tiny request to prove the key and model work."""
    reply = ask(request, session, user, "check", "Reply with the two characters 你好 and nothing else.",
                [{"role": "user", "parts": [{"text": "Say hello."}]}])
    return CheckOut(reply=str(reply)[:40], provider=getattr(request.state, "ai_provider", "gemini"))


class LocalChoice(BaseModel):
    tag: str
    label: str
    download: str
    needs: str
    installed: bool


class PullState(BaseModel):
    model: str
    running: bool
    status: str
    done: int
    total: int
    error: str | None


class LocalStatus(BaseModel):
    running: bool
    download_page: str
    ram_gb: float
    gpu: str | None
    vram_gb: float
    recommended: str
    chosen: str
    chosen_installed: bool
    installed: list[str]
    choices: list[LocalChoice]
    pull: PullState | None


def _pull_job(request: Request) -> PullJob:
    if not hasattr(request.app.state, "pull_job"):
        request.app.state.pull_job = PullJob()
    return request.app.state.pull_job


@router.get("/local", response_model=LocalStatus)
def local_status(request: Request, user: UserDep) -> LocalStatus:
    """Is Ollama running, what this PC can manage, and which models are downloaded."""
    pc = machine.detect()
    installed = local_client(request).installed()
    have = installed or []
    chosen = local_model(user)
    pull = _pull_job(request).snapshot()
    return LocalStatus(
        running=installed is not None, download_page=DOWNLOAD_PAGE, ram_gb=pc.ram_gb, gpu=pc.gpu, vram_gb=pc.vram_gb,
        recommended=machine.recommend(pc), chosen=chosen, chosen_installed=any(same_model(chosen, m) for m in have),
        installed=have,
        choices=[LocalChoice(tag=c.tag, label=c.label, download=c.download, needs=c.needs,
                             installed=any(same_model(c.tag, m) for m in have)) for c in machine.CHOICES],
        pull=PullState(**pull) if pull else None,
    )


class PullIn(BaseModel):
    model: str = Field(min_length=3, max_length=60, pattern=r"^[a-z0-9.:\-]+$")


@router.post("/local/pull", response_model=PullState, status_code=status.HTTP_202_ACCEPTED)
def pull_model(body: PullIn, request: Request, _: UserDep) -> PullState:
    """Start downloading a model through Ollama; GET /ai/local shows the progress."""
    if body.model not in {c.tag for c in machine.CHOICES}:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Choose one of the listed models.")
    if local_client(request).installed() is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail="Ollama isn't running. Install or start it first.")
    return PullState(**_pull_job(request).start(local_client(request), body.model))
