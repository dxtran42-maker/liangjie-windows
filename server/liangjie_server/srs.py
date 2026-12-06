"""SM-2 spaced repetition with four buttons (Again, Hard, Good, Easy).

Based on SuperMemo's SM-2 (Wozniak, 1990) as most flashcard apps use it:
  * ease starts at 2.5 and never drops below 1.3,
  * a new card goes 1 day, then 6 days, then interval x ease,
  * Again resets the card and brings it back in 10 minutes,
  * Hard grows the interval by 1.2 and lowers ease; Easy adds a bonus.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import IntEnum


class Rating(IntEnum):
    AGAIN = 1
    HARD = 2
    GOOD = 3
    EASY = 4


MIN_EASE = 1.3
START_EASE = 2.5
EASY_BONUS = 1.3
RELEARN_DELAY = timedelta(minutes=10)
MAX_INTERVAL_DAYS = 3650


@dataclass(frozen=True)
class CardState:
    ease: float = START_EASE
    interval_days: int = 0
    repetitions: int = 0
    lapses: int = 0


@dataclass(frozen=True)
class Scheduled:
    state: CardState
    due_at: datetime


def schedule(state: CardState, rating: Rating, now: datetime) -> Scheduled:
    ease, interval, reps, lapses = state.ease, state.interval_days, state.repetitions, state.lapses

    if rating == Rating.AGAIN:
        new = CardState(max(MIN_EASE, ease - 0.2), 0, 0, lapses + (1 if reps > 0 else 0))
        return Scheduled(new, now + RELEARN_DELAY)

    if rating == Rating.HARD:
        ease = max(MIN_EASE, ease - 0.15)
        interval = 1 if reps == 0 else max(interval + 1, round(interval * 1.2))
    elif rating == Rating.GOOD:
        interval = 1 if reps == 0 else 6 if reps == 1 else max(interval + 1, round(interval * ease))
    else:  # EASY
        interval = 4 if reps == 0 else max(interval + 1, round(interval * ease * EASY_BONUS))
        ease += 0.15

    interval = min(interval, MAX_INTERVAL_DAYS)
    new = CardState(round(ease, 3), interval, reps + 1, lapses)
    return Scheduled(new, now + timedelta(days=interval))


def describe(due_at: datetime, now: datetime) -> str:
    """Short label for a button: '10 min', '1 d', '6 d', '3 mo'."""
    seconds = (due_at - now).total_seconds()
    if seconds < 3600:
        return f"{max(1, round(seconds / 60))} min"
    days = seconds / 86400
    if days < 30:
        return f"{round(days)} d"
    if days < 365:
        return f"{round(days / 30)} mo"
    return f"{days / 365:.1f} y"


def previews(state: CardState, now: datetime) -> dict[str, str]:
    return {r.name.lower(): describe(schedule(state, r, now).due_at, now) for r in Rating}
