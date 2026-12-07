from datetime import UTC, datetime

from fastapi import APIRouter

from ..deps import SessionDep, UserDep
from ..schemas import DEFAULT_SETTINGS, UserOut, UserPatch
from .auth import user_out

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserOut)
def me(user: UserDep) -> UserOut:
    return user_out(user)


@router.patch("/me", response_model=UserOut)
def update_me(body: UserPatch, user: UserDep, session: SessionDep) -> UserOut:
    # When each field changed, so the PC and the phone merge settings field by field.
    stamp = datetime.now(UTC).isoformat()
    stamps = dict(user.settings_stamps or {})
    if body.display_name is not None:
        user.display_name = body.display_name.strip()
        stamps["display_name"] = stamp
    if body.settings is not None:
        changes = body.settings.model_dump(mode="json", exclude_unset=True)
        # A new dict, so SQLAlchemy sees the JSON column change.
        user.settings = {**DEFAULT_SETTINGS, **(user.settings or {}), **changes}
        stamps.update(dict.fromkeys(changes, stamp))
    user.settings_stamps = stamps
    session.add(user)
    session.commit()
    return user_out(user)
