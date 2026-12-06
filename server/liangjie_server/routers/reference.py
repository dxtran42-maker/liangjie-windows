"""Dictionary, word splitting, stroke data and the reading room."""

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select

from .. import reference
from ..deps import SessionDep, UserDep
from ..models import Card, Vocabulary
from ..progress import current_level, learner_week

router = APIRouter(tags=["reference"])


class DictionaryEntry(BaseModel):
    simplified: str
    traditional: str
    pinyin: str
    pinyin_numbered: str
    tones: list[int]
    meanings: list[str]
    # Set when the word is in the course word list.
    word_id: int | None = None
    app_level: int | None = None
    in_deck: bool = False


def _entries(session, user_id: int, entries: list[reference.Entry]) -> list[DictionaryEntry]:
    words = {w.simplified: w for w in session.scalars(
        select(Vocabulary).where(Vocabulary.simplified.in_({e.simplified for e in entries})))}
    deck = set(session.scalars(select(Card.word_id).where(Card.user_id == user_id)))
    out = []
    for e in entries:
        word = words.get(e.simplified)
        out.append(DictionaryEntry(
            simplified=e.simplified,
            traditional=e.traditional,
            pinyin=reference.numbered_to_marked(e.pinyin_numbered),
            pinyin_numbered=e.pinyin_numbered,
            tones=[int(s[-1]) if s[-1].isdigit() else 5 for s in e.pinyin_numbered.split()],
            meanings=list(e.glosses),
            word_id=word.id if word else None,
            app_level=word.app_level if word else None,
            in_deck=bool(word and word.id in deck),
        ))
    return out


@router.get("/dictionary", response_model=list[DictionaryEntry])
def search(user: UserDep, session: SessionDep, q: str = Query(min_length=1, max_length=40),
           limit: int = Query(30, ge=1, le=100)) -> list[DictionaryEntry]:
    levels = _course_levels(session)
    return _entries(session, user.id, reference.search(q, limit, priority=lambda e: levels.get(e.simplified, 9)))


_LEVELS: dict[str, int] = {}


def _course_levels(session) -> dict[str, int]:
    """Course words rank first in search, lowest level first."""
    if not _LEVELS:
        _LEVELS.update((s, lvl) for s, lvl in session.execute(select(Vocabulary.simplified, Vocabulary.app_level)))
    return _LEVELS


class SegmentIn(BaseModel):
    text: str = Field(min_length=1, max_length=5000)


class Token(BaseModel):
    text: str
    is_word: bool
    entries: list[DictionaryEntry]


@router.post("/text/segment", response_model=list[Token])
def segment(body: SegmentIn, user: UserDep, session: SessionDep) -> list[Token]:
    pieces = reference.segment(body.text)
    tokens = []
    for piece in pieces:
        entries = reference.lookup(piece)
        tokens.append(Token(text=piece, is_word=bool(entries), entries=_entries(session, user.id, entries[:3]) if entries else []))
    return tokens


class StrokeData(BaseModel):
    character: str
    strokes: list[str]
    medians: list[list[list[float]]]
    radStrokes: list[int] | None = None  # noqa: N815 - Hanzi Writer's field name


@router.get("/strokes/{character}", response_model=StrokeData)
def strokes(character: str, _: UserDep) -> StrokeData:
    data = reference.strokes().get(character)
    if len(character) != 1 or data is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=f"No stroke data for {character!r}.")
    return StrokeData(character=character, **data)


class ReadingSummary(BaseModel):
    id: str
    level: int
    week: int
    title: str
    english_title: str
    characters: int
    unlocked: bool


class Reading(ReadingSummary):
    text: str
    english: str


def _summary(r: dict, level: int, week: int) -> dict:
    return {**r, "characters": sum(1 for c in r["text"] if reference.HANZI.match(c)),
            "unlocked": r["level"] < level or (r["level"] == level and r["week"] <= week)}


@router.get("/readings", response_model=list[ReadingSummary])
def readings(user: UserDep, session: SessionDep) -> list[dict]:
    level, week = current_level(user), learner_week(session, user)
    # Your own level first, then the levels before it (most recent first), then the ones to come.
    order = sorted(reference.readings(), key=lambda r: (r["level"] > level, -r["level"] if r["level"] <= level else r["level"], r["week"]))
    return [_summary(r, level, week) for r in order]


@router.get("/readings/{reading_id}", response_model=Reading)
def reading(reading_id: str, user: UserDep, session: SessionDep) -> dict:
    for r in reference.readings():
        if r["id"] == reading_id:
            return _summary(r, current_level(user), learner_week(session, user))
    raise HTTPException(status.HTTP_404_NOT_FOUND, detail="There is no such reading.")
