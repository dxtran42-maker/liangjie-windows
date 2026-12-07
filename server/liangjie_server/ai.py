"""Shared plumbing for AI features: the stored key, the daily limit and error messages."""

from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException, Request, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import gemini
from .models import AiCall, User
from .progress import user_settings

KEY_NAME = "gemini_api_key"


def start_of_today() -> datetime:
    local_midnight = datetime.now().astimezone().replace(hour=0, minute=0, second=0, microsecond=0)
    return local_midnight.astimezone(UTC)


def used_today(session: Session, user: User) -> int:
    return session.scalar(select(func.count(AiCall.id)).where(AiCall.user_id == user.id, AiCall.at >= start_of_today())) or 0


def daily_limit(request: Request, user: User) -> int:
    """The learner's own daily limit; in the cloud never above the server's ceiling."""
    limit = int(user_settings(user)["ai_daily_limit"])
    settings = request.app.state.settings
    return min(limit, settings.ai_daily_cap) if settings.cloud else limit


def get_key(request: Request) -> str | None:
    return request.app.state.secrets.get(KEY_NAME)


def ask(request: Request, session: Session, user: User, kind: str, system: str, contents: list[dict[str, Any]],
        schema: dict[str, Any] | None = None) -> Any:
    """Make one AI request on the learner's behalf, or raise an HTTP error the app can explain.

    409: no key yet (the app offers its offline alternative); 429: today's limit reached;
    502: Google rejected the key or the reply; 503: Gemini can't be reached.
    """
    key = get_key(request)
    if not key:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Add your Gemini key in Settings to use this.")
    settings = user_settings(user)
    limit = daily_limit(request, user)
    if used_today(session, user) >= limit:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS,
                            detail=f"You have used today's {limit} AI requests. Change the limit in Settings, or carry on tomorrow.")
    generate = getattr(request.app.state, "gemini", gemini.generate)
    call = AiCall(user_id=user.id, kind=kind, ok=False)
    session.add(call)
    try:
        result = generate(key, settings["ai_model"], system, contents, schema)
        call.ok = True
        return result
    except gemini.GeminiError as error:
        code = status.HTTP_503_SERVICE_UNAVAILABLE if error.kind == "offline" else status.HTTP_502_BAD_GATEWAY
        if error.kind == "quota":
            code = status.HTTP_429_TOO_MANY_REQUESTS
        raise HTTPException(code, detail=str(error)) from error
    finally:
        session.commit()
