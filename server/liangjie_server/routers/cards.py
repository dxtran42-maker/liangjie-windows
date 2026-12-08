"""The review deck: adding new words, due cards and SM-2 ratings."""

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import and_, func, select

from ..deps import SessionDep, UserDep
from ..models import Card, CourseWeek, ReviewLog, Vocabulary
from ..progress import current_level, current_week
from ..schemas import WordOut
from ..srs import CardState, Rating, previews, schedule

router = APIRouter(prefix="/cards", tags=["cards"])


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=UTC)


class CardOut(BaseModel):
    id: int
    word: WordOut
    ease: float
    interval_days: int
    repetitions: int
    lapses: int
    due_at: datetime
    is_new: bool
    # What each button would do, e.g. {"again": "10 min", "good": "6 d"}.
    next_intervals: dict[str, str]


class Summary(BaseModel):
    due_now: int
    due_today: int
    new_available: int
    total_cards: int
    reviewed_today: int
    level: int
    week: int


class AddCards(BaseModel):
    word_ids: list[int] = Field(min_length=1, max_length=200)


class ReviewIn(BaseModel):
    rating: Rating
    duration_ms: int = Field(0, ge=0, le=3_600_000)


def _card_out(card: Card, word: Vocabulary, now: datetime) -> CardOut:
    state = CardState(card.ease, card.interval_days, card.repetitions, card.lapses)
    return CardOut(
        id=card.id,
        word=WordOut.model_validate(word),
        ease=card.ease,
        interval_days=card.interval_days,
        repetitions=card.repetitions,
        lapses=card.lapses,
        due_at=_aware(card.due_at),
        is_new=card.repetitions == 0 and card.last_reviewed_at is None,
        next_intervals=previews(state, now),
    )


def _start_of_today() -> datetime:
    local_midnight = datetime.now().astimezone().replace(hour=0, minute=0, second=0, microsecond=0)
    return local_midnight.astimezone(UTC)


def _new_words_query(user_id: int, level: int, week: int):
    in_deck = select(Card.word_id).where(Card.user_id == user_id)
    return (
        select(Vocabulary)
        .where(Vocabulary.app_level == level, Vocabulary.intro_week <= week, Vocabulary.id.not_in(in_deck))
        .order_by(Vocabulary.intro_week, Vocabulary.id)
    )


def _weeks_in_level(session, level: int) -> int:
    return session.scalar(select(func.max(CourseWeek.week)).where(CourseWeek.level == level)) or 24


@router.get("/summary", response_model=Summary)
def summary(user: UserDep, session: SessionDep) -> Summary:
    now = datetime.now(UTC)
    level = current_level(user)
    week = current_week(user, _weeks_in_level(session, level))
    end_of_today = _start_of_today() + timedelta(days=1)
    count = lambda q: session.scalar(select(func.count()).select_from(q.subquery())) or 0  # noqa: E731
    mine = select(Card).where(Card.user_id == user.id)
    return Summary(
        due_now=count(mine.where(Card.due_at <= now)),
        due_today=count(mine.where(Card.due_at < end_of_today)),
        new_available=count(_new_words_query(user.id, level, week)),
        total_cards=count(mine),
        reviewed_today=count(select(ReviewLog).where(ReviewLog.user_id == user.id, ReviewLog.reviewed_at >= _start_of_today())),
        level=level,
        week=week,
    )


@router.get("/new", response_model=list[WordOut])
def new_words(user: UserDep, session: SessionDep, limit: int = Query(4, ge=1, le=50)) -> list[Vocabulary]:
    """Words from the current and earlier weeks that are not in the deck yet, oldest week first."""
    level = current_level(user)
    week = current_week(user, _weeks_in_level(session, level))
    return list(session.scalars(_new_words_query(user.id, level, week).limit(limit)))


@router.post("", response_model=list[CardOut], status_code=status.HTTP_201_CREATED)
def add_cards(body: AddCards, user: UserDep, session: SessionDep) -> list[CardOut]:
    now = datetime.now(UTC)
    words = {w.id: w for w in session.scalars(select(Vocabulary).where(Vocabulary.id.in_(body.word_ids)))}
    missing = set(body.word_ids) - set(words)
    if missing:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=f"Unknown word ids: {sorted(missing)}")
    existing = {c.word_id: c for c in session.scalars(select(Card).where(Card.user_id == user.id, Card.word_id.in_(body.word_ids)))}
    cards = []
    for word_id in dict.fromkeys(body.word_ids):
        card = existing.get(word_id) or Card(user_id=user.id, word_id=word_id, due_at=now, created_at=now)
        session.add(card)
        cards.append(card)
    session.commit()
    return [_card_out(c, words[c.word_id], now) for c in cards]


@router.get("/due", response_model=list[CardOut])
def due_cards(user: UserDep, session: SessionDep, limit: int = Query(50, ge=1, le=500),
              ahead_hours: int = Query(0, ge=0, le=96)) -> list[CardOut]:
    """Cards due now; ``ahead_hours`` also lists those due soon, for the phone to keep offline."""
    now = datetime.now(UTC)
    until = now + timedelta(hours=ahead_hours)
    rows = session.execute(
        select(Card, Vocabulary)
        .join(Vocabulary, and_(Vocabulary.id == Card.word_id))
        .where(Card.user_id == user.id, Card.due_at <= until)
        .order_by(Card.due_at, Card.id)
        .limit(limit)
    ).all()
    return [_card_out(card, word, now) for card, word in rows]


@router.post("/{card_id}/review", response_model=CardOut)
def review(card_id: int, body: ReviewIn, user: UserDep, session: SessionDep) -> CardOut:
    card = session.get(Card, card_id)
    if card is None or card.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="That card is not in your deck.")
    now = datetime.now(UTC)
    before = card.interval_days
    result = schedule(CardState(card.ease, card.interval_days, card.repetitions, card.lapses), body.rating, now)
    card.ease, card.interval_days = result.state.ease, result.state.interval_days
    card.repetitions, card.lapses = result.state.repetitions, result.state.lapses
    card.due_at, card.last_reviewed_at = result.due_at, now
    session.add(ReviewLog(user_id=user.id, card_id=card.id, rating=int(body.rating), interval_before=before,
                          interval_after=card.interval_days, duration_ms=body.duration_ms, reviewed_at=now))
    session.commit()
    return _card_out(card, session.get(Vocabulary, card.word_id), now)


@router.delete("/{card_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove(card_id: int, user: UserDep, session: SessionDep) -> None:
    card = session.get(Card, card_id)
    if card is None or card.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="That card is not in your deck.")
    session.delete(card)
    session.commit()
