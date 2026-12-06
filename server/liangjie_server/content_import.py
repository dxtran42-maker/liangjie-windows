"""Load the bundled course content (content/*.json) into the database.

Runs at start-up and from the command line:  python -m liangjie_server.content_import
Words are matched on their simplified form, so cards made from them keep working when the
content is updated. Curriculum tables are replaced as a whole.
"""

import hashlib
import json
from pathlib import Path
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .models import WordExample, Checkpoint, ContentInfo, CourseWeek, Dialogue, GrammarPoint, Level, Radical, RoutineBlock, Vocabulary

CONTENT_DIR = Path(__file__).resolve().parent / "content"
VOCAB_FIELDS = ("traditional", "pinyin", "tones", "meaning", "pos", "hsk_level", "app_level", "intro_week", "source")


def content_version() -> str:
    digest = hashlib.sha256()
    for name in ("vocabulary.json", "curriculum.json", "examples.json"):
        path = CONTENT_DIR / name
        if path.exists():
            digest.update(path.read_bytes())
    return digest.hexdigest()[:16]


def _load(name: str) -> Any:
    return json.loads((CONTENT_DIR / name).read_text(encoding="utf-8"))


def import_content(session: Session, force: bool = False) -> bool:
    """Import if the bundled content changed since the last import. Returns True if it ran."""
    version = content_version()
    current = session.get(ContentInfo, "version")
    if current is not None and current.value == version and not force:
        return False

    curriculum = _load("curriculum.json")
    for table in (RoutineBlock, CourseWeek, GrammarPoint, Dialogue, Checkpoint, Radical):
        session.execute(delete(table))
    session.flush()

    existing_levels = {lvl.number: lvl for lvl in session.scalars(select(Level))}
    for data in curriculum["levels"]:
        level = existing_levels.get(data["number"]) or Level(number=data["number"])
        for key, value in data.items():
            setattr(level, key, value)
        session.add(level)
    session.flush()

    for level, blocks in curriculum["routines"].items():
        for position, block in enumerate(blocks):
            session.add(RoutineBlock(level=int(level), position=position, **block))
    for level, weeks in curriculum["weeks"].items():
        session.add_all(CourseWeek(level=int(level), **week) for week in weeks)
    for level, points in curriculum["grammar"].items():
        session.add_all(GrammarPoint(level=int(level), **point) for point in points)
    for level, dialogues in curriculum["dialogues"].items():
        session.add_all(Dialogue(level=int(level), **dialogue) for dialogue in dialogues)
    for level, checkpoints in curriculum["checkpoints"].items():
        session.add_all(Checkpoint(level=int(level), **checkpoint) for checkpoint in checkpoints)
    session.add_all(Radical(**radical) for radical in curriculum["radicals"])
    session.merge(ContentInfo(key="weekly_checklist", value=json.dumps(curriculum["weekly_checklist"], ensure_ascii=False)))

    words = {word.simplified: word for word in session.scalars(select(Vocabulary))}
    for data in _load("vocabulary.json"):
        word = words.get(data["simplified"])
        if word is None:
            session.add(Vocabulary(simplified=data["simplified"], **{k: data[k] for k in VOCAB_FIELDS}))
        elif not word.reviewed:
            # A reviewed word keeps its checked text; only its placement follows the course.
            for key in VOCAB_FIELDS:
                setattr(word, key, data[key])
        else:
            word.app_level, word.intro_week = data["app_level"], data["intro_week"]

    import_examples(session)
    session.merge(ContentInfo(key="version", value=version))
    session.commit()
    return True


def import_examples(session: Session) -> None:
    """Bundled (Tatoeba) sentences are replaced as a whole; Gemini's and tutor-checked ones stay."""
    path = CONTENT_DIR / "examples.json"
    if not path.exists():
        return
    session.execute(delete(WordExample).where(WordExample.source == "tatoeba", WordExample.reviewed.is_(False)))
    kept = {(e.word, e.chinese) for e in session.scalars(select(WordExample))}
    for item in _load("examples.json"):
        if (item["word"], item["chinese"]) not in kept:
            session.add(WordExample(word=item["word"], chinese=item["chinese"], pinyin=item["pinyin"],
                                    english=item["english"], source="tatoeba"))


def main() -> None:
    from sqlalchemy.orm import sessionmaker

    from .config import get_settings
    from .db import make_engine, run_migrations

    url = get_settings().resolved_database_url()
    run_migrations(url)
    with sessionmaker(bind=make_engine(url))() as session:
        ran = import_content(session, force=True)
    print("content imported" if ran else "content already up to date")


if __name__ == "__main__":
    main()
