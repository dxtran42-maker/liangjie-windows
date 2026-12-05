"""Practice records and drills: handwriting, grammar ordering, tone listening, speech."""

import random
import re
from collections import Counter, defaultdict
from datetime import UTC, datetime

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field
from sqlalchemy import select

from .. import reference
from ..deps import SessionDep, UserDep
from ..models import CourseWeek, Dialogue, GrammarPoint, PracticeAttempt, Vocabulary
from ..progress import current_level, current_week

router = APIRouter(prefix="/practice", tags=["practice"])


class AttemptIn(BaseModel):
    kind: str = Field(pattern="^(writing|grammar|tone|speech)$")
    item: str = Field(min_length=1, max_length=200)
    mode: str = Field("", max_length=12)
    correct: bool = False
    value: int = Field(0, ge=-1000, le=1000)
    expected: int = Field(0, ge=0, le=1000)


class AttemptOut(AttemptIn):
    id: int
    at: datetime


@router.post("/attempts", response_model=AttemptOut, status_code=201)
def record(body: AttemptIn, user: UserDep, session: SessionDep) -> AttemptOut:
    row = PracticeAttempt(user_id=user.id, **body.model_dump(), at=datetime.now(UTC))
    session.add(row)
    session.commit()
    return AttemptOut(id=row.id, at=row.at, **body.model_dump())


# Writing ---------------------------------------------------------------

class CharacterProgress(BaseModel):
    character: str
    attempts: int
    best_mistakes: int
    from_memory: bool


class WritingSummary(BaseModel):
    characters_practised: int
    characters_from_memory: int
    target: int
    characters: list[CharacterProgress]


@router.get("/writing/summary", response_model=WritingSummary)
def writing_summary(user: UserDep, session: SessionDep) -> WritingSummary:
    """A character counts as handwritten once it is written from memory with at most 2 slips."""
    rows = session.scalars(select(PracticeAttempt).where(PracticeAttempt.user_id == user.id, PracticeAttempt.kind == "writing"))
    by_char: dict[str, list[PracticeAttempt]] = defaultdict(list)
    for row in rows:
        if row.mode in ("trace", "memory"):
            by_char[row.item].append(row)
    chars = [
        CharacterProgress(
            character=ch,
            attempts=len(attempts),
            best_mistakes=min(a.value for a in attempts),
            from_memory=any(a.mode == "memory" and a.value <= 2 for a in attempts),
        )
        for ch, attempts in by_char.items()
    ]
    chars.sort(key=lambda c: (not c.from_memory, c.character))
    level = current_level(user)
    target = {1: 100, 2: 250, 3: 400, 4: 700, 5: 1200}[level]
    return WritingSummary(characters_practised=len(chars), characters_from_memory=sum(c.from_memory for c in chars),
                          target=target, characters=chars)


# Grammar ---------------------------------------------------------------

class Drill(BaseModel):
    id: str
    pattern_number: int | None
    pattern: str
    # The course week the pattern or dialogue is taught.
    week: int
    chinese: str
    pinyin: str
    english: str
    # The sentence split into pieces to put in order (punctuation stays attached).
    pieces: list[str]
    shuffled: list[str]


def split_for_drill(sentence: str) -> list[str]:
    """Words from the dictionary splitter, with trailing punctuation joined to the word before it."""
    pieces: list[str] = []
    for token in reference.segment(sentence.strip()):
        token = token.strip()
        if not token:
            continue
        if not reference.HANZI.search(token) and pieces:
            pieces[-1] += token
        else:
            pieces.append(token)
    return pieces


def _shuffle(pieces: list[str], seed: str) -> list[str]:
    rng = random.Random(seed)
    shuffled = pieces[:]
    for _ in range(10):
        rng.shuffle(shuffled)
        if shuffled != pieces or len(pieces) < 2:
            break
    return shuffled


@router.get("/grammar/drills", response_model=list[Drill])
def grammar_drills(user: UserDep, session: SessionDep, level: int | None = Query(None, ge=1, le=5),
                   all_weeks: bool = False) -> list[Drill]:
    """Sentence-ordering drills from the level's patterns and the dialogues opened so far."""
    level = level or current_level(user)
    weeks = session.scalar(select(CourseWeek.week).where(CourseWeek.level == level).order_by(CourseWeek.week.desc())) or 24
    week = weeks if all_weeks or level < current_level(user) else current_week(user, weeks)
    drills: list[Drill] = []
    for g in session.scalars(select(GrammarPoint).where(GrammarPoint.level == level, GrammarPoint.week <= week).order_by(GrammarPoint.number)):
        pieces = split_for_drill(g.example)
        drills.append(Drill(id=f"{level}:{g.number}", pattern_number=g.number, pattern=g.pattern, week=g.week, chinese=g.example,
                            pinyin=g.pinyin, english=g.meaning, pieces=pieces, shuffled=_shuffle(pieces, g.example)))
    for d in session.scalars(select(Dialogue).where(Dialogue.level == level, Dialogue.week <= week).order_by(Dialogue.number)):
        for i, line in enumerate(d.lines):
            # One sentence per drill; long lines are split at sentence ends.
            for j, sentence in enumerate(s for s in re.split(r"(?<=[。！？])", line["chinese"]) if s.strip()):
                pieces = split_for_drill(sentence)
                if len(pieces) < 3:
                    continue
                drills.append(Drill(id=f"{level}:d{d.number}.{i}.{j}", pattern_number=None, pattern=f"Dialogue {d.number}: {d.title}", week=d.week,
                                    chinese=sentence, pinyin=line["pinyin"], english=line["english"], pieces=pieces,
                                    shuffled=_shuffle(pieces, sentence)))
    return drills


class PatternScore(BaseModel):
    item: str
    attempts: int
    correct: int


@router.get("/grammar/summary", response_model=list[PatternScore])
def grammar_summary(user: UserDep, session: SessionDep) -> list[PatternScore]:
    tally: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for row in session.scalars(select(PracticeAttempt).where(PracticeAttempt.user_id == user.id, PracticeAttempt.kind == "grammar")):
        tally[row.item][0] += 1
        tally[row.item][1] += int(row.correct)
    return [PatternScore(item=k, attempts=v[0], correct=v[1]) for k, v in sorted(tally.items())]


# Tones -----------------------------------------------------------------

class ToneItem(BaseModel):
    character: str
    pinyin: str
    tone: int
    meaning: str


@router.get("/tones/items", response_model=list[ToneItem])
def tone_items(user: UserDep, session: SessionDep, count: int = Query(10, ge=1, le=50), seed: int | None = None) -> list[ToneItem]:
    """Single-character words from the learner's level, balanced across tones 1-4."""
    level = current_level(user)
    words = session.scalars(select(Vocabulary).where(Vocabulary.app_level <= level, Vocabulary.app_level >= max(1, level - 1)))
    by_tone: dict[int, list[Vocabulary]] = defaultdict(list)
    for w in words:
        if len(w.simplified) == 1 and len(w.tones) == 1 and w.tones[0] in (1, 2, 3, 4):
            by_tone[w.tones[0]].append(w)
    rng = random.Random(seed)
    items: list[ToneItem] = []
    for i in range(count):
        tone = (i % 4) + 1
        if by_tone[tone]:
            w = rng.choice(by_tone[tone])
            meaning = w.meaning.split(";")[0].strip()
            items.append(ToneItem(character=w.simplified, pinyin=w.pinyin, tone=tone,
                                  meaning=meaning if len(meaning) <= 48 else meaning[:45].rsplit(" ", 1)[0] + "…"))
    rng.shuffle(items)
    return items


class ToneStats(BaseModel):
    attempts: int
    correct: int
    # confusion[expected][answered] for tones 1-4
    confusion: dict[str, dict[str, int]]


@router.get("/tones/summary", response_model=ToneStats)
def tone_summary(user: UserDep, session: SessionDep) -> ToneStats:
    rows = list(session.scalars(select(PracticeAttempt).where(PracticeAttempt.user_id == user.id, PracticeAttempt.kind == "tone")))
    counts = Counter((r.expected, r.value) for r in rows)
    confusion = {str(e): {str(a): counts.get((e, a), 0) for a in range(1, 5)} for e in range(1, 5)}
    return ToneStats(attempts=len(rows), correct=sum(r.correct for r in rows), confusion=confusion)
