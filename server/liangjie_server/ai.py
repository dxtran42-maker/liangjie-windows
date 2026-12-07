"""Shared plumbing for AI features: which AI answers (the local model through Ollama, or Gemini),
the stored Gemini key, the daily limit and error messages."""

from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException, Request, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import gemini, machine
from .ollama import Ollama, OllamaError, has_audio, same_model
from .models import AiCall, User
from .progress import user_settings

KEY_NAME = "gemini_api_key"


def start_of_today() -> datetime:
    local_midnight = datetime.now().astimezone().replace(hour=0, minute=0, second=0, microsecond=0)
    return local_midnight.astimezone(UTC)


def used_today(session: Session, user: User) -> int:
    """Gemini requests today. The local model is free, so it doesn't count."""
    return session.scalar(select(func.count(AiCall.id)).where(
        AiCall.user_id == user.id, AiCall.at >= start_of_today(), AiCall.provider == "gemini")) or 0


def local_client(request: Request) -> Ollama:
    return getattr(request.app.state, "ollama", None) or Ollama(request.app.state.settings.ollama_url)


def local_model(user: User) -> str:
    """The chosen local model, or the one that suits this PC."""
    return user_settings(user).get("ai_local_model") or machine.recommend(machine.detect())


def _local_ready(request: Request, user: User) -> tuple[bool, str]:
    """(ready, why not) for the local model."""
    installed = local_client(request).installed()
    if installed is None:
        return False, "Ollama isn't running. Start Ollama (or install it from Settings), or switch to Gemini."
    model = local_model(user)
    if not any(same_model(model, name) for name in installed):
        return False, f"The model {model} isn't downloaded yet. Download it in Settings under AI tutor."
    return True, ""


def daily_limit(request: Request, user: User) -> int:
    """The learner's own daily limit; in the cloud never above the server's ceiling."""
    limit = int(user_settings(user)["ai_daily_limit"])
    settings = request.app.state.settings
    return min(limit, settings.ai_daily_cap) if settings.cloud else limit


def provider_for(request: Request, user: User) -> str:
    """The AI to use: the learner's choice on the PC; always Gemini on the cloud server."""
    if request.app.state.settings.cloud:
        return "gemini"
    return user_settings(user).get("ai_provider", "auto")


def get_key(request: Request) -> str | None:
    return request.app.state.secrets.get(KEY_NAME)


def ask(request: Request, session: Session, user: User, kind: str, system: str, contents: list[dict[str, Any]],
        schema: dict[str, Any] | None = None, provider: str | None = None) -> Any:
    """Make one AI request on the learner's behalf, or raise an HTTP error the app can explain.

    Settings choose the AI: "local" (Ollama on this PC only), "gemini", or "auto" (local first,
    Gemini as the backup when the local model can't answer, for example a spoken answer).
    409: no AI is set up (the app offers its offline alternative); 429: today's Gemini limit reached;
    502: a bad key or reply; 503: the AI can't be reached.
    """
    settings = user_settings(user)
    provider = "gemini" if request.app.state.settings.cloud else (provider or provider_for(request, user))
    key = get_key(request) if provider != "local" else None
    if provider in ("local", "auto"):
        ready, why = (False, "The model on this PC can't hear recordings. Type your answer, or add a Gemini key.") \
            if has_audio(contents) else _local_ready(request, user)
        if ready:
            try:
                return _record(request, session, user, kind, "local",
                               lambda: local_client(request).chat(local_model(user), system, contents, schema))
            except OllamaError as error:
                if provider == "local" or not key:
                    code = status.HTTP_409_CONFLICT if error.kind == "missing" else (
                        status.HTTP_503_SERVICE_UNAVAILABLE if error.kind == "offline" else status.HTTP_502_BAD_GATEWAY)
                    raise HTTPException(code, detail=str(error)) from error
        elif provider == "local":
            raise HTTPException(status.HTTP_409_CONFLICT, detail=why)
        elif not key:
            raise HTTPException(status.HTTP_409_CONFLICT, detail=why if has_audio(contents) else
                                "Set up the AI tutor in Settings: download the free model for this PC, or add a Gemini key.")
    if not key:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Add your Gemini key in Settings to use this.")
    limit = daily_limit(request, user)
    if used_today(session, user) >= limit:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS,
                            detail=f"You have used today's {limit} Gemini requests. Change the limit in Settings, or carry on tomorrow.")
    generate = getattr(request.app.state, "gemini", gemini.generate)
    try:
        return _record(request, session, user, kind, "gemini", lambda: generate(key, settings["ai_model"], system, contents, schema))
    except gemini.GeminiError as error:
        code = status.HTTP_503_SERVICE_UNAVAILABLE if error.kind == "offline" else status.HTTP_502_BAD_GATEWAY
        if error.kind == "quota":
            code = status.HTTP_429_TOO_MANY_REQUESTS
        raise HTTPException(code, detail=str(error)) from error


def _record(request: Request, session: Session, user: User, kind: str, provider: str, call: Any) -> Any:
    """Run one request and log it. request.state.ai_provider tells the caller which AI answered."""
    request.state.ai_provider = provider
    row = AiCall(user_id=user.id, kind=kind, provider=provider, ok=False)
    session.add(row)
    try:
        result = call()
        row.ok = True
        return result
    finally:
        session.commit()
