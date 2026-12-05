"""Checkpoint self-tests from the study plan (for example weeks 4, 12 and 24 at Level 1).

Each paper has three automatic parts built from the words and patterns taught
up to the checkpoint (word meanings, tone listening, sentence order) and the
plan's own spoken task, which the learner marks themselves (ideally with a
tutor). A paper is generated from a seed, so the server can regenerate and
mark it without storing it.
"""

import random
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select

from ..deps import SessionDep, UserDep
from ..models import Checkpoint, TestResult, User, Vocabulary
from ..progress import current_level, current_week, weeks_in_level
from .practice import grammar_drills

router = APIRouter(prefix="/tests", tags=["tests"])
PASS_PERCENT = 80
WORD_QUESTIONS = 20
TONE_QUESTIONS = 10
SENTENCE_QUESTIONS = 5


class WordQuestion(BaseModel):
    simplified: str
    pinyin: str
    options: list[str]


class ToneQuestion(BaseModel):
    character: str
    pinyin: str
    meaning: str


class SentenceQuestion(BaseModel):
    english: str
    shuffled: list[str]


class Paper(BaseModel):
    level: int
    week: int
    seed: int
    task: str
    pass_mark: str
    words: list[WordQuestion]
    tones: list[ToneQuestion]
    sentences: list[SentenceQuestion]


class Answers(BaseModel):
    seed: int
    words: list[int] = Field(default_factory=list)  # chosen option index per word question
    tones: list[int] = Field(default_factory=list)  # 1-4 per tone question
    sentences: list[list[str]] = Field(default_factory=list)  # pieces in the learner's order
    self_passed: bool = False


class Result(BaseModel):
    id: int
    level: int
    week: int
    score: int
    words_right: int
    words_total: int
    tones_right: int
    tones_total: int
    sentences_right: int
    sentences_total: int
    self_passed: bool
    passed: bool
    missed_words: list[str]
    at: datetime


class CheckpointStatus(BaseModel):
    level: int
    week: int
    task: str
    pass_mark: str
    available: bool
    attempts: int
    best_score: int | None
    passed: bool
    last_at: datetime | None


def _checkpoint(session, level: int, week: int) -> Checkpoint:
    cp = session.scalar(select(Checkpoint).where(Checkpoint.level == level, Checkpoint.week == week))
    if cp is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="There is no checkpoint for that week.")
    return cp


def _paper(session, user: User, cp: Checkpoint, seed: int) -> tuple[Paper, dict]:
    rng = random.Random(seed)
    pool = list(session.scalars(select(Vocabulary).where(Vocabulary.app_level == cp.level, Vocabulary.intro_week <= cp.week)
                                .order_by(Vocabulary.id)))
    meanings = [w.meaning.split(";")[0].strip() for w in pool]
    picks = rng.sample(range(len(pool)), min(WORD_QUESTIONS, len(pool)))
    words, word_keys = [], []
    for i in picks:
        right = meanings[i]
        distractors = rng.sample([m for m in set(meanings) if m != right], 3)
        options = distractors + [right]
        rng.shuffle(options)
        words.append(WordQuestion(simplified=pool[i].simplified, pinyin=pool[i].pinyin, options=options))
        word_keys.append(options.index(right))

    singles = [w for w in pool if len(w.simplified) == 1 and len(w.tones) == 1 and 1 <= w.tones[0] <= 4]
    tone_picks = rng.sample(singles, min(TONE_QUESTIONS, len(singles)))
    tones = [ToneQuestion(character=w.simplified, pinyin=w.pinyin, meaning=w.meaning.split(";")[0][:48]) for w in tone_picks]

    drills = [d for d in grammar_drills(user, session, level=cp.level, all_weeks=True) if d.week <= cp.week]
    sentence_picks = rng.sample(drills, min(SENTENCE_QUESTIONS, len(drills)))
    sentences = [SentenceQuestion(english=d.english, shuffled=d.shuffled) for d in sentence_picks]

    paper = Paper(level=cp.level, week=cp.week, seed=seed, task=cp.task, pass_mark=cp.pass_mark,
                  words=words, tones=tones, sentences=sentences)
    key = {"words": word_keys, "word_text": [pool[i].simplified for i in picks],
           "tones": [w.tones[0] for w in tone_picks], "tone_text": [w.simplified for w in tone_picks],
           "sentences": ["".join(d.pieces) for d in sentence_picks]}
    return paper, key


@router.get("", response_model=list[CheckpointStatus])
def checkpoints(user: UserDep, session: SessionDep) -> list[CheckpointStatus]:
    level = current_level(user)
    weeks = weeks_in_level(session, level)
    week = current_week(user, weeks)
    out = []
    # Checkpoints of the current level and the levels before it (later levels would only be noise).
    for cp in session.scalars(select(Checkpoint).where(Checkpoint.level <= level).order_by(Checkpoint.level, Checkpoint.week)):
        results = list(session.scalars(select(TestResult).where(TestResult.user_id == user.id, TestResult.level == cp.level,
                                                                TestResult.week == cp.week).order_by(TestResult.at)))
        out.append(CheckpointStatus(
            level=cp.level, week=cp.week, task=cp.task, pass_mark=cp.pass_mark,
            available=cp.level < level or (cp.level == level and cp.week <= week + 1),
            attempts=len(results),
            best_score=max((r.score for r in results), default=None),
            passed=any(r.passed for r in results),
            last_at=_aware(results[-1].at) if results else None,
        ))
    return out


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=UTC)


@router.get("/{level}/{week}/paper", response_model=Paper)
def paper(level: int, week: int, user: UserDep, session: SessionDep, seed: int | None = Query(None, ge=0)) -> Paper:
    cp = _checkpoint(session, level, week)
    return _paper(session, user, cp, seed if seed is not None else random.randrange(1, 2**31))[0]


@router.post("/{level}/{week}/submit", response_model=Result)
def submit(level: int, week: int, body: Answers, user: UserDep, session: SessionDep) -> Result:
    cp = _checkpoint(session, level, week)
    _, key = _paper(session, user, cp, body.seed)
    words_right = sum(1 for i, k in enumerate(key["words"]) if i < len(body.words) and body.words[i] == k)
    tones_right = sum(1 for i, k in enumerate(key["tones"]) if i < len(body.tones) and body.tones[i] == k)
    sentences_right = sum(1 for i, k in enumerate(key["sentences"]) if i < len(body.sentences) and "".join(body.sentences[i]) == k)
    total = len(key["words"]) + len(key["tones"]) + len(key["sentences"])
    score = round(100 * (words_right + tones_right + sentences_right) / total) if total else 0
    passed = score >= PASS_PERCENT and body.self_passed
    missed = [key["word_text"][i] for i, k in enumerate(key["words"]) if i >= len(body.words) or body.words[i] != k]
    missed += [key["tone_text"][i] for i, k in enumerate(key["tones"]) if i >= len(body.tones) or body.tones[i] != k]
    row = TestResult(user_id=user.id, level=level, week=week, score=score, self_passed=body.self_passed, passed=passed,
                     details={"words": [words_right, len(key["words"])], "tones": [tones_right, len(key["tones"])],
                              "sentences": [sentences_right, len(key["sentences"])], "missed": missed, "seed": body.seed},
                     at=datetime.now(UTC))
    session.add(row)
    session.commit()
    return Result(id=row.id, level=level, week=week, score=score, words_right=words_right, words_total=len(key["words"]),
                  tones_right=tones_right, tones_total=len(key["tones"]), sentences_right=sentences_right,
                  sentences_total=len(key["sentences"]), self_passed=body.self_passed, passed=passed,
                  missed_words=list(dict.fromkeys(missed)), at=row.at)
