"""The daily timed session, the study calendar, streaks and the weekly review."""

import json
from datetime import UTC, date, datetime, timedelta

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from ..deps import SessionDep, UserDep
from ..models import Card, ContentInfo, CourseWeek, ReviewLog, RoutineBlock, StudySession, User, Vocabulary, WeeklyReview
from ..progress import current_level, current_week, user_settings

router = APIRouter(tags=["study"])


class Block(BaseModel):
    kind: str
    title: str
    detail: str
    minutes: int
    seconds_spent: int = 0
    done: bool = False


class SessionOut(BaseModel):
    id: int
    day: str
    level: int
    week: int
    blocks: list[Block]
    started_at: datetime
    finished_at: datetime | None
    minutes_planned: int
    minutes_spent: int


class BlockUpdate(BaseModel):
    seconds_spent: int | None = Field(None, ge=0, le=6 * 3600)
    done: bool | None = None


def _aware(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def _out(s: StudySession) -> SessionOut:
    blocks = [Block(**b) for b in s.blocks]
    return SessionOut(
        id=s.id, day=s.day, level=s.level, week=s.week, blocks=blocks,
        started_at=_aware(s.started_at), finished_at=_aware(s.finished_at),
        minutes_planned=sum(b.minutes for b in blocks),
        minutes_spent=round(sum(b.seconds_spent for b in blocks) / 60),
    )


def scale_minutes(minutes: list[int], target: int) -> list[int]:
    """Stretch or shrink the routine to the learner's daily minutes, keeping proportions (5 min floor)."""
    total = sum(minutes)
    if not total or target == total:
        return minutes
    scaled = [max(5, round(m * target / total)) for m in minutes]
    # Put any rounding difference on the largest block.
    diff = target - sum(scaled)
    biggest = scaled.index(max(scaled))
    scaled[biggest] = max(5, scaled[biggest] + diff)
    return scaled


def _weeks_in_level(session, level: int) -> int:
    return session.scalar(select(func.max(CourseWeek.week)).where(CourseWeek.level == level)) or 24


def _today(day: str | None) -> str:
    return day or date.today().isoformat()


@router.post("/sessions/today", response_model=SessionOut)
def today_session(user: UserDep, session: SessionDep, day: str | None = Query(None, pattern=r"^\d{4}-\d{2}-\d{2}$")) -> SessionOut:
    """Today's session, created from the level's routine on first call."""
    key = _today(day)
    existing = session.scalar(select(StudySession).where(StudySession.user_id == user.id, StudySession.day == key))
    if existing:
        return _out(existing)
    level = current_level(user)
    week = current_week(user, _weeks_in_level(session, level), date.fromisoformat(key))
    routine = list(session.scalars(select(RoutineBlock).where(RoutineBlock.level == level).order_by(RoutineBlock.position)))
    minutes = scale_minutes([b.minutes for b in routine], int(user_settings(user)["daily_minutes"]))
    blocks = [Block(kind=b.kind, title=b.title, detail=b.detail, minutes=m).model_dump() for b, m in zip(routine, minutes, strict=True)]
    study = StudySession(user_id=user.id, day=key, level=level, week=week, blocks=blocks)
    session.add(study)
    try:
        session.commit()
    except IntegrityError:
        # Two windows (or React's double start in development) asked at once: use the one that won.
        session.rollback()
        study = session.scalar(select(StudySession).where(StudySession.user_id == user.id, StudySession.day == key))
    return _out(study)


@router.patch("/sessions/{session_id}/blocks/{index}", response_model=SessionOut)
def update_block(session_id: int, index: int, body: BlockUpdate, user: UserDep, session: SessionDep) -> SessionOut:
    study = session.get(StudySession, session_id)
    if study is None or study.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="That session is not yours.")
    if not 0 <= index < len(study.blocks):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="There is no such block.")
    blocks = [dict(b) for b in study.blocks]
    if body.seconds_spent is not None:
        blocks[index]["seconds_spent"] = max(blocks[index]["seconds_spent"], body.seconds_spent)
    if body.done is not None:
        blocks[index]["done"] = body.done
    study.blocks = blocks
    study.finished_at = datetime.now(UTC) if all(b["done"] for b in blocks) else None
    session.commit()
    return _out(study)


class DayStats(BaseModel):
    day: str
    minutes: int
    blocks_done: int
    blocks_total: int
    reviews: int


def _review_counts(session, user_id: int, start: date, end: date) -> dict[str, int]:
    """Reviews per local day between start and end (inclusive)."""
    begin = datetime.combine(start, datetime.min.time()).astimezone(UTC)
    finish = datetime.combine(end + timedelta(days=1), datetime.min.time()).astimezone(UTC)
    counts: dict[str, int] = {}
    for (reviewed_at,) in session.execute(
        select(ReviewLog.reviewed_at).where(ReviewLog.user_id == user_id, ReviewLog.reviewed_at >= begin, ReviewLog.reviewed_at < finish)
    ):
        local = _aware(reviewed_at).astimezone().date().isoformat()
        counts[local] = counts.get(local, 0) + 1
    return counts


def _days(session, user_id: int, start: date, end: date) -> list[DayStats]:
    sessions = {s.day: s for s in session.scalars(select(StudySession).where(
        StudySession.user_id == user_id, StudySession.day >= start.isoformat(), StudySession.day <= end.isoformat()))}
    reviews = _review_counts(session, user_id, start, end)
    out = []
    for key in sorted(set(sessions) | set(reviews)):
        s = sessions.get(key)
        out.append(DayStats(
            day=key,
            minutes=round(sum(b["seconds_spent"] for b in s.blocks) / 60) if s else 0,
            blocks_done=sum(1 for b in s.blocks if b["done"]) if s else 0,
            blocks_total=len(s.blocks) if s else 0,
            reviews=reviews.get(key, 0),
        ))
    return out


@router.get("/progress/calendar", response_model=list[DayStats])
def calendar(user: UserDep, session: SessionDep,
             start: date = Query(...), end: date = Query(...)) -> list[DayStats]:
    if end < start or (end - start).days > 400:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Pick a range of up to 400 days.")
    return _days(session, user.id, start, end)


def studied(day: DayStats) -> bool:
    return day.blocks_done > 0 or day.reviews > 0


def streak(days: list[DayStats], today: date) -> int:
    """Consecutive study days ending today, or yesterday if today isn't done yet."""
    done = {d.day for d in days if studied(d)}
    cursor = today if today.isoformat() in done else today - timedelta(days=1)
    count = 0
    while cursor.isoformat() in done:
        count += 1
        cursor -= timedelta(days=1)
    return count


class LevelCount(BaseModel):
    level: int
    in_deck: int
    learned: int
    total: int


class Summary(BaseModel):
    level: int
    week: int
    weeks_in_level: int
    streak: int
    days_studied: int
    minutes_total: int
    minutes_this_week: int
    reviews_total: int
    words: list[LevelCount]
    next_checkpoint_week: int | None


@router.get("/progress/summary", response_model=Summary)
def summary(user: UserDep, session: SessionDep, today: date | None = None) -> Summary:
    today = today or date.today()
    level = current_level(user)
    weeks = _weeks_in_level(session, level)
    week = current_week(user, weeks, today)
    history = _days(session, user.id, today - timedelta(days=400), today)
    monday = today - timedelta(days=today.weekday())
    totals = {lvl: n for lvl, n in session.execute(select(Vocabulary.app_level, func.count()).group_by(Vocabulary.app_level))}
    in_deck = dict(session.execute(
        select(Vocabulary.app_level, func.count()).join(Card, Card.word_id == Vocabulary.id)
        .where(Card.user_id == user.id).group_by(Vocabulary.app_level)).tuples().all())
    learned = dict(session.execute(
        select(Vocabulary.app_level, func.count()).join(Card, Card.word_id == Vocabulary.id)
        .where(Card.user_id == user.id, Card.interval_days >= 21).group_by(Vocabulary.app_level)).tuples().all())
    from ..models import Checkpoint  # local import keeps the top tidy

    next_cp = session.scalar(select(func.min(Checkpoint.week)).where(Checkpoint.level == level, Checkpoint.week >= week))
    return Summary(
        level=level, week=week, weeks_in_level=weeks,
        streak=streak(history, today),
        days_studied=sum(1 for d in history if studied(d)),
        minutes_total=sum(d.minutes for d in history),
        minutes_this_week=sum(d.minutes for d in history if d.day >= monday.isoformat()),
        reviews_total=session.scalar(select(func.count(ReviewLog.id)).where(ReviewLog.user_id == user.id)) or 0,
        words=[LevelCount(level=lvl, in_deck=in_deck.get(lvl, 0), learned=learned.get(lvl, 0), total=totals.get(lvl, 0))
               for lvl in sorted(totals)],
        next_checkpoint_week=next_cp,
    )


class WeekProgress(BaseModel):
    week: int
    words_total: int
    words_in_deck: int


@router.get("/progress/levels/{level}", response_model=list[WeekProgress])
def level_progress(level: int, user: UserDep, session: SessionDep) -> list[WeekProgress]:
    totals = dict(session.execute(select(Vocabulary.intro_week, func.count()).where(Vocabulary.app_level == level)
                                  .group_by(Vocabulary.intro_week)).tuples().all())
    mine = dict(session.execute(select(Vocabulary.intro_week, func.count()).join(Card, Card.word_id == Vocabulary.id)
                                .where(Vocabulary.app_level == level, Card.user_id == user.id)
                                .group_by(Vocabulary.intro_week)).tuples().all())
    weeks = _weeks_in_level(session, level)
    return [WeekProgress(week=w, words_total=totals.get(w, 0), words_in_deck=mine.get(w, 0)) for w in range(1, weeks + 1)]


class WeeklyReviewOut(BaseModel):
    level: int
    week: int
    items: list[str]
    checked: list[int]
    note: str
    days_studied: int
    minutes: int
    reviews: int
    new_cards: int


class WeeklyReviewIn(BaseModel):
    checked: list[int] = Field(default_factory=list, max_length=20)
    note: str = Field("", max_length=4000)


def _week_range(user: User, week: int) -> tuple[date, date] | None:
    start = user_settings(user).get("start_date")
    if not start:
        return None
    first = date.fromisoformat(start) + timedelta(days=7 * (week - 1))
    return first, first + timedelta(days=6)


def _weekly(session, user: User, level: int, week: int) -> WeeklyReviewOut:
    row = session.scalar(select(WeeklyReview).where(WeeklyReview.user_id == user.id, WeeklyReview.level == level, WeeklyReview.week == week))
    checklist_row = session.get(ContentInfo, "weekly_checklist")
    items = json.loads(checklist_row.value).get(str(level), []) if checklist_row else []
    days_studied = minutes = reviews = new_cards = 0
    span = _week_range(user, week)
    if span:
        stats = _days(session, user.id, *span)
        days_studied = sum(1 for d in stats if studied(d))
        minutes = sum(d.minutes for d in stats)
        reviews = sum(d.reviews for d in stats)
        begin = datetime.combine(span[0], datetime.min.time()).astimezone(UTC)
        end = datetime.combine(span[1] + timedelta(days=1), datetime.min.time()).astimezone(UTC)
        new_cards = session.scalar(select(func.count(Card.id)).where(Card.user_id == user.id, Card.created_at >= begin, Card.created_at < end)) or 0
    return WeeklyReviewOut(level=level, week=week, items=items, checked=list(row.checked) if row else [],
                           note=row.note if row else "", days_studied=days_studied, minutes=minutes, reviews=reviews, new_cards=new_cards)


@router.get("/progress/weekly/{level}/{week}", response_model=WeeklyReviewOut)
def get_weekly(level: int, week: int, user: UserDep, session: SessionDep) -> WeeklyReviewOut:
    return _weekly(session, user, level, week)


@router.put("/progress/weekly/{level}/{week}", response_model=WeeklyReviewOut)
def put_weekly(level: int, week: int, body: WeeklyReviewIn, user: UserDep, session: SessionDep) -> WeeklyReviewOut:
    row = session.scalar(select(WeeklyReview).where(WeeklyReview.user_id == user.id, WeeklyReview.level == level, WeeklyReview.week == week))
    if row is None:
        row = WeeklyReview(user_id=user.id, level=level, week=week)
        session.add(row)
    row.checked = sorted(set(body.checked))
    row.note = body.note
    session.commit()
    return _weekly(session, user, level, week)
