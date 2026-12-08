"""Sync: one learner's records shared between the PC, the cloud server and the phone.

The cloud server is the hub. Each device sends what changed since its last sync
and receives what changed on the hub since then. Every change on a database gets
a rising change number (``rev``), so "what changed since" is one query.

How two devices' changes merge (both sides run the same code, so they agree):

* Logs of things that happened (reviews, practice, test results, AI calls,
  chat lines, AI stories and sentences) are kept from both sides; their ``uid``
  means a record is never doubled.
* A card's schedule is never copied: it is replayed from the merged review log
  through the SM-2 scheduler, which is deterministic, so every copy agrees.
* Cards are matched by their word. A deleted card leaves a tombstone; records
  older than the deletion stay deleted, a card added again later comes back.
* Settings and the display name: the newest change wins, field by field.
* Weekly checklist and note: the newest change wins.
* A day's study session: each block keeps the furthest progress from either side.

Rows written while applying the hub's changes on the PC get ``rev`` 0, so they
are not sent back.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import event, func, select, update
from sqlalchemy.orm import Session

from .models import (
    AiCall,
    Card,
    ChatMessage,
    GeneratedReading,
    PracticeAttempt,
    ReviewLog,
    StudySession,
    SyncCounter,
    SyncTombstone,
    TestResult,
    User,
    Vocabulary,
    WeeklyReview,
    WordExample,
)
from .schemas import DEFAULT_SETTINGS
from .srs import CardState, Rating, schedule

# session.info key: set (to the last change number already sent) while the PC merges the cloud's changes.
REMOTE = "sync_remote"
TRACKED = (User, Card, ReviewLog, StudySession, WeeklyReview, PracticeAttempt, TestResult, AiCall, ChatMessage,
           GeneratedReading, WordExample, SyncTombstone)
# Records deleted on one device and deleted on the others too: kind -> model.
DELETABLE = {"card": Card, "reading": GeneratedReading}
PAGE = 500


# Change numbers -------------------------------------------------------------------

def _next_rev(session: Session) -> int:
    connection = session.connection()
    value = connection.execute(
        update(SyncCounter).where(SyncCounter.id == 1).values(value=SyncCounter.value + 1).returning(SyncCounter.value)
    ).scalar()
    if value is None:  # a database made before the counter existed
        connection.execute(SyncCounter.__table__.insert().values(id=1, value=2))
        value = 2
    return int(value)


@event.listens_for(Session, "before_flush")
def _stamp_changes(session: Session, _context, _instances) -> None:  # type: ignore[no-untyped-def]
    changed = [obj for obj in session.new if isinstance(obj, TRACKED)]
    changed += [obj for obj in session.dirty if isinstance(obj, TRACKED) and session.is_modified(obj)]
    gone = [obj for obj in session.deleted if any(isinstance(obj, model) for model in DELETABLE.values())]
    if not changed and not gone:
        return
    # On the PC, writes that merge the cloud's changes get 0 ("already in the cloud"),
    # unless the record also holds a local change not sent yet: then it keeps a number.
    unsent_above = session.info.get(REMOTE)
    fresh: int | None = None

    def rev() -> int:
        nonlocal fresh
        if fresh is None:
            fresh = _next_rev(session)
        return fresh

    for obj in changed:
        if unsent_above is None:
            obj.rev = rev()
        elif obj in session.new or not obj.rev or obj.rev <= unsent_above:
            obj.rev = 0
        else:
            obj.rev = rev()
    for obj in gone:
        stamp = 0 if unsent_above is not None else rev()
        if isinstance(obj, Card):
            word = session.get(Vocabulary, obj.word_id)
            _tombstone(session, obj.user_id, "card", word.simplified if word else str(obj.word_id), stamp)
        elif isinstance(obj, GeneratedReading):
            _tombstone(session, obj.user_id, "reading", obj.uid, stamp)


def _tombstone(session: Session, user_id: int, kind: str, key: str, rev: int, at: datetime | None = None) -> None:
    with session.no_autoflush:
        stone = session.scalar(select(SyncTombstone).where(
            SyncTombstone.user_id == user_id, SyncTombstone.kind == kind, SyncTombstone.key == key))
    if stone is None:
        stone = SyncTombstone(user_id=user_id, kind=kind, key=key)
        session.add(stone)
    stone.deleted_at = at or datetime.now(UTC)
    stone.rev = rev


def current_rev(session: Session) -> int:
    return int(session.scalar(select(SyncCounter.value).where(SyncCounter.id == 1)) or 0)


# Times ----------------------------------------------------------------------------

def _utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    # SQLite hands back naive datetimes; they are stored in UTC.
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def _iso(value: datetime | None) -> str | None:
    value = _utc(value)
    return value.isoformat() if value else None


def _time(value: str | None) -> datetime | None:
    if not value:
        return None
    return _utc(datetime.fromisoformat(value))


# Records out ----------------------------------------------------------------------

def _plain(obj: Any, fields: Iterable[str], times: Iterable[str] = ()) -> dict[str, Any]:
    out = {name: getattr(obj, name) for name in fields}
    for name in times:
        out[name] = _iso(getattr(obj, name))
    return out


LOG_FIELDS: dict[str, tuple[type, tuple[str, ...], tuple[str, ...]]] = {
    "practice": (PracticeAttempt, ("uid", "kind", "item", "mode", "correct", "value", "expected", "score"), ("at",)),
    "test": (TestResult, ("uid", "level", "week", "score", "self_passed", "passed", "details"), ("at",)),
    "ai_call": (AiCall, ("uid", "kind", "ok", "provider"), ("at",)),
    "chat": (ChatMessage, ("uid", "conversation", "role", "chinese", "pinyin", "english", "correction"), ("at",)),
    "reading": (GeneratedReading, ("uid", "level", "week", "title", "english_title", "text", "english"), ("created_at",)),
}


def changes_since(session: Session, user: User, since: int, limit: int = PAGE) -> tuple[list[dict[str, Any]], int, bool]:
    """This user's records changed after change number ``since``, oldest first.

    Returns (changes, the last change number included, whether more remain).
    Rows that arrived from the cloud (rev 0) are left out, unless ``since`` is below 0
    (a full export).
    """
    low = since
    rows: list[tuple[int, int, dict[str, Any]]] = []  # (rev, order, change)

    def take(model, query, kind: str, render) -> None:  # type: ignore[no-untyped-def]
        for obj in session.scalars(query.where(model.rev > low).order_by(model.rev).limit(limit)):
            rows.append((obj.rev, len(rows), {"type": kind, **render(obj)}))

    if user.rev > low:
        rows.append((user.rev, 0, {"type": "user", "key": "me", "display_name": user.display_name,
                                    "settings": user.settings or {}, "stamps": user.settings_stamps or {}}))
    words = dict(session.execute(select(Vocabulary.id, Vocabulary.simplified)).all())
    take(Card, select(Card).where(Card.user_id == user.id), "card",
         lambda c: {"key": words.get(c.word_id, str(c.word_id)), "created_at": _iso(c.created_at)})
    card_words = {c_id: words.get(w_id, str(w_id)) for c_id, w_id in session.execute(
        select(Card.id, Card.word_id).where(Card.user_id == user.id)).all()}
    take(ReviewLog, select(ReviewLog).where(ReviewLog.user_id == user.id), "review",
         lambda r: {"key": r.uid, "word": card_words.get(r.card_id, ""), "rating": r.rating, "duration_ms": r.duration_ms,
                    "reviewed_at": _iso(r.reviewed_at)})
    take(StudySession, select(StudySession).where(StudySession.user_id == user.id), "session",
         lambda s: {"key": s.day, "level": s.level, "week": s.week, "blocks": s.blocks,
                    "started_at": _iso(s.started_at), "finished_at": _iso(s.finished_at)})
    take(WeeklyReview, select(WeeklyReview).where(WeeklyReview.user_id == user.id), "weekly",
         lambda w: {"key": f"{w.level}:{w.week}", "checked": w.checked, "note": w.note, "updated_at": _iso(w.updated_at)})
    for kind, (model, fields, times) in LOG_FIELDS.items():
        take(model, select(model).where(model.user_id == user.id), kind,
             lambda obj, f=fields, t=times: {"key": obj.uid, **_plain(obj, f, t)})
    take(WordExample, select(WordExample).where(WordExample.source == "gemini"), "example",
         lambda e: {"key": e.uid, **_plain(e, ("uid", "word", "chinese", "pinyin", "english"), ("created_at",))})
    take(SyncTombstone, select(SyncTombstone).where(SyncTombstone.user_id == user.id), "deleted",
         lambda t: {"key": f"{t.kind}:{t.key}", "of": t.kind, "id": t.key, "deleted_at": _iso(t.deleted_at)})

    rows.sort(key=lambda row: (row[0], row[1]))
    if len(rows) <= limit:
        return [row[2] for row in rows], max([since, *[row[0] for row in rows]]), False
    # Cut on a change-number boundary so a later page never skips part of one change.
    cut = rows[limit - 1][0]
    page = [row for row in rows if row[0] <= cut]
    if len(page) == len(rows):
        return [row[2] for row in rows], cut, False
    return [row[2] for row in page], cut, True


# Records in -----------------------------------------------------------------------

def _word_id(session: Session, word: str) -> int | None:
    return session.scalar(select(Vocabulary.id).where(Vocabulary.simplified == word))


def _stone(session: Session, user: User, kind: str, key: str) -> SyncTombstone | None:
    return session.scalar(select(SyncTombstone).where(
        SyncTombstone.user_id == user.id, SyncTombstone.kind == kind, SyncTombstone.key == key))


def _card(session: Session, user: User, word: str, created_at: datetime | None) -> Card | None:
    """The learner's card for this word, created if needed.

    A deletion at time T wipes out everything about the card up to T, on every
    device: a creation at or before T is ignored, a later one brings it back.
    """
    word_id = _word_id(session, word)
    if word_id is None:
        return None
    stone = _stone(session, user, "card", word)
    if stone is not None and created_at is not None and created_at <= _utc(stone.deleted_at):
        created_at = None  # from before the deletion: says nothing
        if session.scalar(select(Card.id).where(Card.user_id == user.id, Card.word_id == word_id)) is None:
            return None
    card = session.scalar(select(Card).where(Card.user_id == user.id, Card.word_id == word_id))
    if card is not None:
        if created_at and _utc(card.created_at) > created_at:
            card.created_at = created_at
        return card
    now = datetime.now(UTC)
    card = Card(user_id=user.id, word_id=word_id, created_at=created_at or now, due_at=created_at or now)
    session.add(card)
    session.flush()
    return card


def replay(session: Session, card: Card) -> None:
    """Set a card's schedule from its review log, oldest review first."""
    reviews = list(session.scalars(select(ReviewLog).where(ReviewLog.card_id == card.id)))
    reviews.sort(key=lambda r: (_utc(r.reviewed_at), r.uid))
    state, due, last = CardState(), _utc(card.created_at), None
    for review in reviews:
        when = _utc(review.reviewed_at)
        before = state.interval_days
        result = schedule(state, Rating(review.rating), when)
        state, due, last = result.state, result.due_at, when
        if review.interval_before != before or review.interval_after != state.interval_days:
            review.interval_before, review.interval_after = before, state.interval_days
    new = (state.ease, state.interval_days, state.repetitions, state.lapses, due, last)
    old = (card.ease, card.interval_days, card.repetitions, card.lapses, _utc(card.due_at), _utc(card.last_reviewed_at))
    if new != old:
        card.ease, card.interval_days, card.repetitions, card.lapses = state.ease, state.interval_days, state.repetitions, state.lapses
        card.due_at, card.last_reviewed_at = due, last


def _merge_blocks(mine: list[dict[str, Any]], theirs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if len(mine) != len(theirs):
        # Different routines (the level changed that day): keep the one with more done.
        score = lambda blocks: (sum(bool(b.get("done")) for b in blocks), sum(int(b.get("seconds_spent", 0)) for b in blocks))  # noqa: E731
        return theirs if score(theirs) > score(mine) else mine
    merged = []
    for a, b in zip(mine, theirs, strict=True):
        block = dict(a)
        block["seconds_spent"] = max(int(a.get("seconds_spent", 0)), int(b.get("seconds_spent", 0)))
        block["done"] = bool(a.get("done")) or bool(b.get("done"))
        merged.append(block)
    return merged


def apply_changes(session: Session, user: User, changes: list[dict[str, Any]]) -> int:
    """Merge another device's changes into this database. Returns how many were applied."""
    touched: set[int] = set()
    applied = 0
    # Deletions first: each wipes what came before it here, then anything newer in the
    # same batch (a card added again, a later review) is applied on top.
    ordered = [c for c in changes if c.get("type") == "deleted"] + [c for c in changes if c.get("type") != "deleted"]
    for change in ordered:
        kind = change.get("type")
        if kind == "user":
            applied += _apply_user(user, change)
        elif kind == "card":
            card = _card(session, user, change["key"], _time(change.get("created_at")))
            if card is not None:
                touched.add(card.id)
                applied += 1
        elif kind == "review":
            applied += _apply_review(session, user, change, touched)
        elif kind == "session":
            applied += _apply_session(session, user, change)
        elif kind == "weekly":
            applied += _apply_weekly(session, user, change)
        elif kind in LOG_FIELDS:
            applied += _apply_log(session, user, kind, change)
        elif kind == "example":
            if session.scalar(select(WordExample.id).where(WordExample.uid == change["uid"])) is None:
                session.add(WordExample(uid=change["uid"], word=change["word"], chinese=change["chinese"],
                                        pinyin=change.get("pinyin", ""), english=change.get("english", ""),
                                        source="gemini", created_at=_time(change.get("created_at")) or datetime.now(UTC)))
                applied += 1
        elif kind == "deleted":
            applied += _apply_deleted(session, user, change, touched)
    session.flush()
    for card_id in touched:
        card = session.get(Card, card_id)
        if card is not None:
            replay(session, card)
    return applied


def _apply_user(user: User, change: dict[str, Any]) -> int:
    mine = dict(user.settings_stamps or {})
    theirs = change.get("stamps") or {}
    settings = {**DEFAULT_SETTINGS, **(user.settings or {})}
    applied = 0
    for name, stamp in theirs.items():
        if stamp <= mine.get(name, ""):
            continue
        if name == "display_name":
            user.display_name = str(change.get("display_name") or user.display_name)[:80]
        elif name in DEFAULT_SETTINGS and name in (change.get("settings") or {}):
            settings[name] = change["settings"][name]
        else:
            continue
        mine[name] = stamp
        applied = 1
    if applied:
        user.settings = settings
        user.settings_stamps = mine
    return applied


def _apply_review(session: Session, user: User, change: dict[str, Any], touched: set[int]) -> int:
    if session.scalar(select(ReviewLog.id).where(ReviewLog.uid == change["key"])) is not None:
        return 0
    when = _time(change["reviewed_at"])
    stone = _stone(session, user, "card", change["word"])
    if stone is not None and when <= _utc(stone.deleted_at):
        return 0  # reviewed before the card was deleted on another device
    card = _card(session, user, change["word"], None)
    if card is None:
        return 0
    if _utc(card.created_at) > when:
        card.created_at = when
    session.add(ReviewLog(uid=change["key"], user_id=user.id, card_id=card.id, rating=int(change["rating"]),
                          interval_before=0, interval_after=0, duration_ms=int(change.get("duration_ms", 0)), reviewed_at=when))
    touched.add(card.id)
    return 1


def _apply_session(session: Session, user: User, change: dict[str, Any]) -> int:
    day = change["key"]
    row = session.scalar(select(StudySession).where(StudySession.user_id == user.id, StudySession.day == day))
    theirs_finished = _time(change.get("finished_at"))
    if row is None:
        session.add(StudySession(user_id=user.id, day=day, level=int(change["level"]), week=int(change["week"]),
                                 blocks=change["blocks"], started_at=_time(change["started_at"]), finished_at=theirs_finished))
        return 1
    blocks = _merge_blocks([dict(b) for b in row.blocks], [dict(b) for b in change["blocks"]])
    started = min(_utc(row.started_at), _time(change["started_at"]) or _utc(row.started_at))
    finished = None
    if blocks and all(b.get("done") for b in blocks):
        candidates = [t for t in (_utc(row.finished_at), theirs_finished) if t]
        finished = min(candidates) if candidates else datetime.now(UTC)
    if (blocks, started, finished) == (row.blocks, _utc(row.started_at), _utc(row.finished_at)):
        return 0
    row.blocks, row.started_at, row.finished_at = blocks, started, finished
    return 1


def _apply_weekly(session: Session, user: User, change: dict[str, Any]) -> int:
    level, week = (int(part) for part in change["key"].split(":"))
    row = session.scalar(select(WeeklyReview).where(WeeklyReview.user_id == user.id, WeeklyReview.level == level, WeeklyReview.week == week))
    when = _time(change["updated_at"])
    if row is not None and _utc(row.updated_at) >= when:
        return 0
    if row is None:
        row = WeeklyReview(user_id=user.id, level=level, week=week)
        session.add(row)
    row.checked, row.note, row.updated_at = list(change["checked"]), str(change["note"]), when
    return 1


def _apply_log(session: Session, user: User, kind: str, change: dict[str, Any]) -> int:
    model, fields, times = LOG_FIELDS[kind]
    if session.scalar(select(model.id).where(model.uid == change["uid"])) is not None:
        return 0
    if kind == "reading" and _stone(session, user, "reading", change["uid"]) is not None:
        return 0
    values = {name: change.get(name) for name in fields}
    for name in times:
        values[name] = _time(change.get(name)) or datetime.now(UTC)
    session.add(model(user_id=user.id, **values))
    return 1


def _apply_deleted(session: Session, user: User, change: dict[str, Any], touched: set[int]) -> int:
    kind, key, when = change["of"], change["id"], _time(change["deleted_at"])
    stone = _stone(session, user, kind, key)
    if stone is not None and _utc(stone.deleted_at) >= when:
        return 0
    if kind == "card":
        word_id = _word_id(session, key)
        card = session.scalar(select(Card).where(Card.user_id == user.id, Card.word_id == word_id)) if word_id else None
        if card is not None:
            # Forget everything up to the deletion; keep what happened on another device after it.
            for review in session.scalars(select(ReviewLog).where(ReviewLog.card_id == card.id)):
                if _utc(review.reviewed_at) <= when:
                    session.delete(review)
            session.flush()
            later = session.scalar(select(func.min(ReviewLog.reviewed_at)).where(ReviewLog.card_id == card.id))
            if _utc(card.created_at) > when or later is not None:
                if _utc(card.created_at) <= when:
                    card.created_at = _utc(later)
                touched.add(card.id)  # its schedule now comes from the reviews that are left
            else:
                touched.discard(card.id)
                session.delete(card)
    elif kind == "reading":
        reading = session.scalar(select(GeneratedReading).where(GeneratedReading.uid == key, GeneratedReading.user_id == user.id))
        if reading is not None:
            session.delete(reading)
    else:
        return 0
    session.flush()
    # Record the deletion with its original time (the delete above may already have made a tombstone).
    _tombstone(session, user.id, kind, key, 0 if session.info.get(REMOTE) is not None else _next_rev(session), when)
    return 1


def mark_all_unsent(session: Session, user: User) -> int:
    """Count every record on this PC as not yet sent, so a new, empty cloud server gets all of it.

    Records that once came from the cloud (rev 0) would otherwise never be sent again;
    this makes the PC's copy a full way to rebuild a lost cloud copy.
    """
    rev = _next_rev(session)
    total = 0
    for model in TRACKED:
        if model is User:
            continue
        query = update(model).where(model.rev == 0)
        if hasattr(model, "user_id"):
            query = query.where(model.user_id == user.id)
        total += session.execute(query.values(rev=rev).execution_options(synchronize_session=False)).rowcount or 0
    if user.rev == 0:
        user.rev = rev
    return total
