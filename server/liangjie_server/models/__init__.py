"""ORM models. Tables arrive milestone by milestone (users and content in W1)."""

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def utcnow() -> datetime:
    return datetime.now(UTC)


def new_uid() -> str:
    return str(uuid4())


def _uid() -> Mapped[str]:
    """A unique id that is the same on every device, so synced records are never doubled."""
    return mapped_column(String(36), default=new_uid, unique=True, index=True)


def _rev() -> Mapped[int]:
    """Change number, set on every insert or update (see sync.py). 0 = came from the cloud."""
    return mapped_column(Integer, default=0, index=True)


class Base(DeclarativeBase):
    type_annotation_map = {dict[str, Any]: JSON, list[Any]: JSON}


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(120))
    display_name: Mapped[str] = mapped_column(String(80))
    # Study settings: current_level, daily_minutes, pace_weeks, start_date, theme, avatar_size.
    settings: Mapped[dict[str, Any]] = mapped_column(default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    # When each setting (and "display_name") last changed, so two devices merge field by field.
    settings_stamps: Mapped[dict[str, Any]] = mapped_column(default=dict)
    rev: Mapped[int] = _rev()


class Level(Base):
    __tablename__ = "levels"

    number: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(60))
    hsk: Mapped[str] = mapped_column(String(10))
    cefr: Mapped[str] = mapped_column(String(20))
    words: Mapped[int]
    recognise: Mapped[int]
    handwrite: Mapped[int]
    weeks: Mapped[int]
    daily_minutes: Mapped[int]
    finish_line: Mapped[str] = mapped_column(Text)


class RoutineBlock(Base):
    __tablename__ = "routine_blocks"

    id: Mapped[int] = mapped_column(primary_key=True)
    level: Mapped[int] = mapped_column(ForeignKey("levels.number"), index=True)
    position: Mapped[int]
    kind: Mapped[str] = mapped_column(String(20))
    minutes: Mapped[int]
    title: Mapped[str] = mapped_column(String(60))
    detail: Mapped[str] = mapped_column(Text)


class CourseWeek(Base):
    __tablename__ = "course_weeks"
    __table_args__ = (UniqueConstraint("level", "week"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    level: Mapped[int] = mapped_column(ForeignKey("levels.number"), index=True)
    week: Mapped[int]
    theme: Mapped[str] = mapped_column(String(120))
    grammar: Mapped[str] = mapped_column(Text)
    produce: Mapped[str] = mapped_column(Text)
    checkpoint: Mapped[bool] = mapped_column(default=False)


class Vocabulary(Base):
    __tablename__ = "vocabulary"

    id: Mapped[int] = mapped_column(primary_key=True)
    simplified: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    traditional: Mapped[str] = mapped_column(String(20))
    pinyin: Mapped[str] = mapped_column(String(60))
    tones: Mapped[list[Any]] = mapped_column(default=list)
    meaning: Mapped[str] = mapped_column(Text)
    pos: Mapped[str] = mapped_column(String(30), default="")
    hsk_level: Mapped[str] = mapped_column(String(5), default="")
    app_level: Mapped[int] = mapped_column(Integer, index=True)
    intro_week: Mapped[int] = mapped_column(Integer, index=True)
    source: Mapped[str] = mapped_column(String(20))
    # Set once a tutor (or Viet) has checked the entry.
    reviewed: Mapped[bool] = mapped_column(default=False)


class GrammarPoint(Base):
    __tablename__ = "grammar_points"
    __table_args__ = (UniqueConstraint("level", "number"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    level: Mapped[int] = mapped_column(ForeignKey("levels.number"), index=True)
    number: Mapped[int]
    pattern: Mapped[str] = mapped_column(String(80))
    example: Mapped[str] = mapped_column(Text)
    pinyin: Mapped[str] = mapped_column(Text)
    meaning: Mapped[str] = mapped_column(Text)
    week: Mapped[int]


class Dialogue(Base):
    __tablename__ = "dialogues"
    __table_args__ = (UniqueConstraint("level", "number"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    level: Mapped[int] = mapped_column(ForeignKey("levels.number"), index=True)
    number: Mapped[int]
    title: Mapped[str] = mapped_column(String(80))
    week: Mapped[int]
    # [{speaker, chinese, pinyin, english}]
    lines: Mapped[list[Any]] = mapped_column(default=list)


class Checkpoint(Base):
    __tablename__ = "checkpoints"
    __table_args__ = (UniqueConstraint("level", "week"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    level: Mapped[int] = mapped_column(ForeignKey("levels.number"), index=True)
    week: Mapped[int]
    task: Mapped[str] = mapped_column(Text)
    pass_mark: Mapped[str] = mapped_column(Text)


class Radical(Base):
    __tablename__ = "radicals"

    id: Mapped[int] = mapped_column(primary_key=True)
    radical: Mapped[str] = mapped_column(String(10))
    name: Mapped[str] = mapped_column(String(30))
    meaning: Mapped[str] = mapped_column(String(60))
    examples: Mapped[str] = mapped_column(String(40))


class ContentInfo(Base):
    """Key/value notes about the imported content, such as its version."""

    __tablename__ = "content_info"

    key: Mapped[str] = mapped_column(String(40), primary_key=True)
    value: Mapped[str] = mapped_column(Text)


class Card(Base):
    """One word in one learner's review deck, scheduled by SM-2."""

    __tablename__ = "cards"
    __table_args__ = (UniqueConstraint("user_id", "word_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    word_id: Mapped[int] = mapped_column(ForeignKey("vocabulary.id", ondelete="CASCADE"))
    ease: Mapped[float] = mapped_column(default=2.5)
    interval_days: Mapped[int] = mapped_column(default=0)
    repetitions: Mapped[int] = mapped_column(default=0)
    lapses: Mapped[int] = mapped_column(default=0)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, default=utcnow)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    last_reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    rev: Mapped[int] = _rev()


class ReviewLog(Base):
    __tablename__ = "review_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    uid: Mapped[str] = _uid()
    rev: Mapped[int] = _rev()
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    card_id: Mapped[int] = mapped_column(ForeignKey("cards.id", ondelete="CASCADE"), index=True)
    rating: Mapped[int]
    interval_before: Mapped[int]
    interval_after: Mapped[int]
    duration_ms: Mapped[int] = mapped_column(default=0)
    reviewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, default=utcnow)


class StudySession(Base):
    """One day's study: the routine blocks for the learner's level and how far they got."""

    __tablename__ = "study_sessions"
    __table_args__ = (UniqueConstraint("user_id", "day"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    rev: Mapped[int] = _rev()
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    day: Mapped[str] = mapped_column(String(10), index=True)  # local date, YYYY-MM-DD
    level: Mapped[int]
    week: Mapped[int]
    # [{kind, title, detail, minutes, seconds_spent, done}]
    blocks: Mapped[list[Any]] = mapped_column(default=list)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)


class WeeklyReview(Base):
    """The weekly checklist and a short note, one per course week."""

    __tablename__ = "weekly_reviews"
    __table_args__ = (UniqueConstraint("user_id", "level", "week"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    rev: Mapped[int] = _rev()
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    level: Mapped[int]
    week: Mapped[int]
    checked: Mapped[list[Any]] = mapped_column(default=list)  # indexes of ticked checklist items
    note: Mapped[str] = mapped_column(Text, default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class PracticeAttempt(Base):
    """One practice result: a written character, a grammar drill or a tone answer."""

    __tablename__ = "practice_attempts"

    id: Mapped[int] = mapped_column(primary_key=True)
    uid: Mapped[str] = _uid()
    rev: Mapped[int] = _rev()
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    # writing | grammar | tone | speech
    kind: Mapped[str] = mapped_column(String(12), index=True)
    # writing: the character; grammar: "level:pattern"; tone: the syllable's character; speech: the text
    item: Mapped[str] = mapped_column(String(200), index=True)
    # writing: watch|trace|memory; grammar: order|choose; tone: listen; speech: record
    mode: Mapped[str] = mapped_column(String(12), default="")
    correct: Mapped[bool] = mapped_column(default=False)
    # writing: mistakes; tone: answered tone; speech: score 0-100
    value: Mapped[int] = mapped_column(default=0)
    expected: Mapped[int] = mapped_column(default=0)
    # writing: the server's shape score 0-100 from the drawn strokes (null when not scored)
    score: Mapped[int | None] = mapped_column(Integer, default=None)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, default=utcnow)


class TestResult(Base):
    """A checkpoint self-test result."""

    __tablename__ = "test_results"
    __test__ = False  # not a pytest class

    id: Mapped[int] = mapped_column(primary_key=True)
    uid: Mapped[str] = _uid()
    rev: Mapped[int] = _rev()
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    level: Mapped[int]
    week: Mapped[int]
    score: Mapped[int]  # automatic part, percent
    self_passed: Mapped[bool] = mapped_column(default=False)
    passed: Mapped[bool] = mapped_column(default=False)
    details: Mapped[dict[str, Any]] = mapped_column(default=dict)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, default=utcnow)


# AI features (Gemini) and example sentences -----------------------------------

class WordExample(Base):
    """An example sentence for a word, keyed by the word's simplified form."""

    __tablename__ = "word_examples"

    id: Mapped[int] = mapped_column(primary_key=True)
    uid: Mapped[str] = _uid()
    rev: Mapped[int] = _rev()
    word: Mapped[str] = mapped_column(String(40), index=True)
    chinese: Mapped[str] = mapped_column(Text)
    pinyin: Mapped[str] = mapped_column(Text, default="")
    english: Mapped[str] = mapped_column(Text, default="")
    # tatoeba | gemini
    source: Mapped[str] = mapped_column(String(12), default="tatoeba")
    # Set when a tutor has checked the sentence; reviewed sentences survive content updates.
    reviewed: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AiCall(Base):
    """One request to the AI service, counted against the daily limit."""

    __tablename__ = "ai_calls"

    id: Mapped[int] = mapped_column(primary_key=True)
    uid: Mapped[str] = _uid()
    rev: Mapped[int] = _rev()
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    # examples | chat | story | check
    kind: Mapped[str] = mapped_column(String(12))
    # gemini | local (only Gemini requests count against the daily limit)
    provider: Mapped[str] = mapped_column(String(8), default="gemini", server_default="gemini")
    ok: Mapped[bool] = mapped_column(default=True)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, default=utcnow)


class ChatMessage(Base):
    """A line of a conversation with Lín lǎoshī."""

    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    uid: Mapped[str] = _uid()
    rev: Mapped[int] = _rev()
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    conversation: Mapped[str] = mapped_column(String(36), index=True)
    # learner | tutor
    role: Mapped[str] = mapped_column(String(8))
    chinese: Mapped[str] = mapped_column(Text)
    pinyin: Mapped[str] = mapped_column(Text, default="")
    english: Mapped[str] = mapped_column(Text, default="")
    # The tutor's gentle correction of the learner's previous line, if it needed one.
    correction: Mapped[str] = mapped_column(Text, default="")
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, default=utcnow)


class GeneratedReading(Base):
    """A graded story written by the AI for a level and week, kept for the reading room."""

    __tablename__ = "generated_readings"

    id: Mapped[int] = mapped_column(primary_key=True)
    uid: Mapped[str] = _uid()
    rev: Mapped[int] = _rev()
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    level: Mapped[int]
    week: Mapped[int]
    title: Mapped[str] = mapped_column(String(80))
    english_title: Mapped[str] = mapped_column(String(120))
    text: Mapped[str] = mapped_column(Text)
    english: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


# Sync between the PC, the cloud and the phone (see sync.py) ---------------------

class SyncCounter(Base):
    """One row: the last change number handed out on this database."""

    __tablename__ = "sync_counter"

    id: Mapped[int] = mapped_column(primary_key=True)
    value: Mapped[int] = mapped_column(default=0)


class SyncTombstone(Base):
    """A record that was deleted, so the deletion reaches the other devices too."""

    __tablename__ = "sync_tombstones"
    __table_args__ = (UniqueConstraint("user_id", "kind", "key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(20))
    key: Mapped[str] = mapped_column(String(80))
    deleted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    rev: Mapped[int] = _rev()


class SyncMeta(Base):
    """The PC's side of Cloud sync: the cloud address, how far it has synced, the last result."""

    __tablename__ = "sync_meta"

    key: Mapped[str] = mapped_column(String(40), primary_key=True)
    value: Mapped[str] = mapped_column(Text, default="")
