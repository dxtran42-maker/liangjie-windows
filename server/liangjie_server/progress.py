"""Where a learner is in the course, from their settings."""

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .models import CourseWeek, User
from .schemas import DEFAULT_SETTINGS


def user_settings(user: User) -> dict:
    return {**DEFAULT_SETTINGS, **(user.settings or {})}


def current_level(user: User) -> int:
    return int(user_settings(user)["current_level"])


def current_week(user: User, total_weeks: int = 24, today: date | None = None) -> int:
    """Week 1 is the first seven days from the start date; clamped to the course."""
    start = user_settings(user).get("start_date")
    if not start:
        return 1
    today = today or date.today()
    week = (today - date.fromisoformat(start)).days // 7 + 1
    return max(1, min(week, total_weeks))


def weeks_in_level(session: Session, level: int) -> int:
    """Course weeks at a level: 24, or 48 and 72 at Levels 4 and 5, which run several courses."""
    return session.scalar(select(func.max(CourseWeek.week)).where(CourseWeek.level == level)) or 24


def learner_week(session: Session, user: User, today: date | None = None) -> int:
    """The learner's week in their current level."""
    return current_week(user, weeks_in_level(session, current_level(user)), today)
