"""Example sentences for words: from Tatoeba (bundled), or written by Gemini on demand and kept."""

from collections import defaultdict

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select

from ..ai import ask
from ..example_fill import FillJob
from ..deps import SessionDep, UserDep
from ..models import Vocabulary, WordExample
from ..progress import current_level
from ..reference import pinyin_for

router = APIRouter(tags=["examples"])

PER_WORD = 2
LEVEL_HSK = {1: "HSK 1–2", 2: "HSK 3", 3: "HSK 4", 4: "HSK 5–6", 5: "HSK 7–9"}


class Example(BaseModel):
    id: int
    chinese: str
    pinyin: str
    english: str
    source: str
    reviewed: bool
    # Where the word sits in the sentence, as [start, end) character offsets; null if not found.
    highlight: list[int] | None


class ExamplesIn(BaseModel):
    words: list[str] = Field(min_length=1, max_length=30)
    # Ask Gemini for words that have no sentence yet (needs the key; costs one request).
    generate: bool = False


class ExamplesOut(BaseModel):
    examples: dict[str, list[Example]]
    # Why no new sentences were written, when generation was asked for but could not run.
    note: str | None = None


def _out(e: WordExample) -> Example:
    start = e.chinese.find(e.word)
    return Example(id=e.id, chinese=e.chinese, pinyin=e.pinyin, english=e.english, source=e.source, reviewed=e.reviewed,
                   highlight=[start, start + len(e.word)] if start >= 0 else None)


ITEM = {
    "type": "OBJECT",
    "properties": {
        "word": {"type": "STRING"},
        "sentences": {"type": "ARRAY", "items": {
            "type": "OBJECT",
            "properties": {"chinese": {"type": "STRING"}, "pinyin": {"type": "STRING"}, "english": {"type": "STRING"}},
            "required": ["chinese", "pinyin", "english"],
        }},
    },
    "required": ["word", "sentences"],
}
# An object at the top (not a bare list): small local models follow it more reliably.
SCHEMA = {"type": "OBJECT", "properties": {"words": {"type": "ARRAY", "items": ITEM}}, "required": ["words"]}


def _items(reply: object) -> list:
    """The per-word entries, whether the reply is {"words": [...]}, a bare list, or a single entry."""
    if isinstance(reply, dict):
        reply = reply.get("words", [reply] if "word" in reply else [])
    return [item for item in reply if isinstance(item, dict)] if isinstance(reply, list) else []


def system_prompt(level: int) -> str:
    return (
        "You write example sentences for a Mandarin learner's flashcards. For each word given, write "
        f"{PER_WORD} short, natural sentences in simplified Chinese that use the word exactly as written, "
        f"showing its most common meaning and typical word order. Keep the other words at or below {LEVEL_HSK[level]} "
        "(HSK 3.0). Sentences: 5 to 15 characters at the first two levels, up to 25 later. Give pinyin with tone marks, "
        "spaced by word, with sentence punctuation; and a natural English translation. No names of real people."
    )


def generate_examples(request: Request, session, user, words: list[str], provider: str | None = None) -> int:
    levels = dict(session.execute(select(Vocabulary.simplified, Vocabulary.app_level).where(Vocabulary.simplified.in_(words))).all())
    level = max([levels.get(w, current_level(user)) for w in words] + [1])
    reply = ask(request, session, user, "examples", system_prompt(level),
                [{"role": "user", "parts": [{"text": "Words: " + "、".join(words)}]}], SCHEMA, provider)
    added = 0
    wanted = set(words)
    provider = getattr(request.state, "ai_provider", "gemini")
    for item in _items(reply):
        word = str(item.get("word", "")).strip()
        if word not in wanted:
            continue
        for sentence in (item.get("sentences") or [])[:PER_WORD]:
            chinese = str(sentence.get("chinese", "")).strip()
            if word not in chinese or len(chinese) > 60:
                continue
            # The small local model's pinyin is unreliable, so it comes from the dictionary instead.
            pinyin = pinyin_for(chinese) if provider == "local" else str(sentence.get("pinyin", "")).strip()
            session.add(WordExample(word=word, chinese=chinese, pinyin=pinyin[:300],
                                    english=str(sentence.get("english", "")).strip()[:300], source=provider))
            added += 1
    session.commit()
    return added


@router.post("/examples", response_model=ExamplesOut)
def examples(body: ExamplesIn, request: Request, user: UserDep, session: SessionDep) -> ExamplesOut:
    words = list(dict.fromkeys(w.strip() for w in body.words if w.strip()))

    def load() -> dict[str, list[WordExample]]:
        found: dict[str, list[WordExample]] = defaultdict(list)
        rows = session.scalars(select(WordExample).where(WordExample.word.in_(words))
                               .order_by(WordExample.reviewed.desc(), WordExample.id))
        for row in rows:
            found[row.word].append(row)
        return found

    found = load()
    note = None
    missing = [w for w in words if not found.get(w)]
    if body.generate and missing:
        try:
            generate_examples(request, session, user, missing)
            found = load()
        except HTTPException as error:
            note = str(error.detail)
    return ExamplesOut(examples={w: [_out(e) for e in found.get(w, [])[:3]] for w in words}, note=note)


class FillState(BaseModel):
    running: bool
    added: int
    remaining: int
    error: str | None


def _fill_job(request: Request) -> FillJob:
    if not hasattr(request.app.state, "fill_job"):
        request.app.state.fill_job = FillJob()
    return request.app.state.fill_job


@router.get("/examples/fill", response_model=FillState)
def fill_status(request: Request, _: UserDep, session: SessionDep) -> FillState:
    """How many course words still have no example sentence, and whether the local model is filling them."""
    return FillState(**_fill_job(request).snapshot(session))


class FillIn(BaseModel):
    run: bool


@router.post("/examples/fill", response_model=FillState)
def fill(body: FillIn, request: Request, user: UserDep, session: SessionDep) -> FillState:
    """Start or stop filling in sentences with the free model on this PC, in the background."""
    job = _fill_job(request)
    if body.run:
        job.start(request.app, user.id, run_inline=getattr(request.app.state, "fill_inline", False))
    else:
        job.stop()
    return FillState(**job.snapshot(session))
