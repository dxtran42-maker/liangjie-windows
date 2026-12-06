"""What Lín lǎoshī knows about the learner when she talks or writes: level, week, theme and words."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import CourseWeek, GrammarPoint, User, Vocabulary
from .progress import current_level, learner_week

LEVEL_HSK = {1: "HSK 1–2 (beginner)", 2: "HSK 3", 3: "HSK 4", 4: "HSK 5–6", 5: "HSK 7–9"}


def learner_context(session: Session, user: User, max_words: int = 160) -> dict:
    level = current_level(user)
    week = learner_week(session, user)
    row = session.scalar(select(CourseWeek).where(CourseWeek.level == level, CourseWeek.week == week))
    grammar = [g.pattern for g in session.scalars(select(GrammarPoint).where(GrammarPoint.level == level, GrammarPoint.week <= week)
                                                   .order_by(GrammarPoint.week.desc()).limit(4))]
    # The most recent words first: those are the ones worth practising.
    words = list(session.scalars(select(Vocabulary.simplified)
                                 .where((Vocabulary.app_level < level) | ((Vocabulary.app_level == level) & (Vocabulary.intro_week <= week)))
                                 .order_by(Vocabulary.app_level.desc(), Vocabulary.intro_week.desc()).limit(max_words)))
    return {"level": level, "week": week, "hsk": LEVEL_HSK[level], "theme": row.theme if row else "",
            "grammar": grammar, "words": words, "name": user.display_name}


def describe(ctx: dict) -> str:
    lines = [f"The learner, {ctx['name']}, is at Level {ctx['level']} ({ctx['hsk']}), course week {ctx['week']}."]
    if ctx["theme"]:
        lines.append(f"This week's theme: {ctx['theme']}.")
    if ctx["grammar"]:
        lines.append("Recent grammar: " + "; ".join(ctx["grammar"]) + ".")
    if ctx["words"]:
        lines.append("Words they have met (most recent first): " + "、".join(ctx["words"]) + ".")
    return " ".join(lines)
